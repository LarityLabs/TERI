#!/usr/bin/env python3
"""Manifest-checked, resumable CPU-first training for TERIModel architecture 1."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.teri_model import (  # noqa: E402
    TOKENIZER_ASCII128_REPLACEMENT_V1,
    parameter_count,
    validate_tokenizer,
)


RUNTIME_LIMITS = {"vocab_size": 1024, "embed_dim": 512, "context_len": 256, "ff_dim": 2048}
MAX_PARAMETERS = 50_000_000
MAX_DATASET_BYTES = 128 * 1024 * 1024
SPLITS = {"train", "validation", "final_eval"}


class TrainingError(ValueError):
    """Raised for invalid configuration, data, or checkpoint state."""


def _sha256_file(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest().upper()
    except OSError as error:
        raise TrainingError(f"cannot hash file {path}: {error}") from error


def _project_relative_file(value: Any, field: str, *, require_exists: bool = True) -> tuple[Path, str]:
    """Resolve a project-relative provenance path without permitting escapes."""
    if not isinstance(value, str) or not value.strip():
        raise TrainingError(f"{field} must be a non-empty project-relative path")
    candidate_text = value.strip()
    candidate_input = Path(candidate_text)
    if candidate_input.is_absolute():
        raise TrainingError(f"{field} must be project-relative")
    candidate = (ROOT / candidate_input).resolve()
    try:
        relative = candidate.relative_to(ROOT)
    except ValueError as error:
        raise TrainingError(f"{field} escapes the TERI project") from error
    if require_exists and not candidate.is_file():
        raise TrainingError(f"{field} must refer to an existing file under the TERI project")
    return candidate, relative.as_posix()


def _digest_field(value: Any, field: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise TrainingError(f"{field} must be a 64-character SHA-256 digest")
    try:
        int(value, 16)
    except ValueError as error:
        raise TrainingError(f"{field} must be a hexadecimal SHA-256 digest") from error
    return value.upper()


def _dataset_transition(config: dict[str, Any]) -> dict[str, Any] | None:
    """Validate and return the opt-in dataset-transition declaration."""
    declaration = config.get("dataset_transition")
    if declaration is None:
        return None
    if not isinstance(declaration, dict):
        raise TrainingError("dataset_transition must be an object")
    expected_fields = {
        "enabled",
        "parent_checkpoint_sha256",
        "parent_dataset_manifest",
        "parent_dataset_manifest_sha256",
        "rationale",
        "evidence_path",
    }
    unexpected = set(declaration) - expected_fields
    if unexpected:
        raise TrainingError(f"dataset_transition contains unsupported fields: {sorted(unexpected)!r}")
    if declaration.get("enabled") is not True:
        raise TrainingError("dataset_transition.enabled must be true for an explicit transition")
    parent_manifest, parent_manifest_relative = _project_relative_file(
        declaration.get("parent_dataset_manifest"), "dataset_transition.parent_dataset_manifest"
    )
    evidence_path, evidence_relative = _project_relative_file(
        declaration.get("evidence_path"), "dataset_transition.evidence_path"
    )
    rationale = declaration.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise TrainingError("dataset_transition.rationale must be non-empty")
    return {
        "parent_checkpoint_sha256": _digest_field(
            declaration.get("parent_checkpoint_sha256"), "dataset_transition.parent_checkpoint_sha256"
        ),
        "parent_dataset_manifest": parent_manifest,
        "parent_dataset_manifest_relative": parent_manifest_relative,
        "parent_dataset_manifest_sha256": _digest_field(
            declaration.get("parent_dataset_manifest_sha256"),
            "dataset_transition.parent_dataset_manifest_sha256",
        ),
        "rationale": rationale.strip(),
        "evidence_path": evidence_path,
        "evidence_relative": evidence_relative,
    }


class TeriLM(nn.Module):
    """Single-layer decoder matching TERIModel architecture code 1."""

    def __init__(self, vocab_size: int, embed_dim: int, context_len: int, ff_dim: int):
        super().__init__()
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.context_len = context_len
        self.ff_dim = ff_dim
        self.e = nn.Parameter(torch.randn(vocab_size, embed_dim) * 0.1)
        self.pos = nn.Parameter(torch.randn(context_len, embed_dim) * 0.1)
        self.q = nn.Linear(embed_dim, embed_dim, bias=False)
        self.k = nn.Linear(embed_dim, embed_dim, bias=False)
        self.v = nn.Linear(embed_dim, embed_dim, bias=False)
        self.o = nn.Linear(embed_dim, embed_dim, bias=False)
        self.f = nn.Linear(embed_dim, ff_dim)
        self.g = nn.Linear(ff_dim, embed_dim)
        self.out = nn.Linear(embed_dim, vocab_size)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        if tokens.ndim != 2 or tokens.shape[1] < 1 or tokens.shape[1] > self.context_len:
            raise ValueError("token batch must have shape [batch, 1..context_len]")
        if bool((tokens < 0).any()) or bool((tokens >= self.vocab_size).any()):
            raise ValueError("token ID outside the configured vocabulary")
        length = tokens.shape[1]
        x = self.e[tokens] + self.pos[:length]
        q = self.q(x)
        k = self.k(x)
        v = self.v(x)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(self.embed_dim)
        causal_mask = torch.ones((length, length), device=tokens.device, dtype=torch.bool).triu(1)
        scores = scores.masked_fill(causal_mask, -torch.inf)
        x = x + self.o(scores.softmax(dim=-1) @ v)
        x = x + self.g(self.f(x).relu())
        return self.out(x)


def _load_json(path: Path) -> dict[str, Any]:
    def invalid_constant(value: str) -> None:
        raise TrainingError(f"non-finite JSON number {value} is not allowed")

    try:
        result = json.loads(path.read_text(encoding="utf-8"), parse_constant=invalid_constant)
    except (OSError, json.JSONDecodeError) as error:
        raise TrainingError(f"cannot read JSON file {path}: {error}") from error
    if not isinstance(result, dict):
        raise TrainingError(f"{path} must contain a JSON object")
    return result


def _require_int(mapping: dict[str, Any], key: str, minimum: int = 1) -> int:
    value = mapping.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise TrainingError(f"{key} must be an integer >= {minimum}")
    return value


def validate_config(config: dict[str, Any]) -> tuple[dict[str, int], dict[str, Any]]:
    model = config.get("model")
    training = config.get("training")
    if not isinstance(model, dict) or not isinstance(training, dict):
        raise TrainingError("configuration must contain 'model' and 'training' objects")
    dimensions = {
        "vocab_size": _require_int(model, "vocab_size"),
        "embed_dim": _require_int(model, "embed_dim"),
        "context_len": _require_int(model, "context_len"),
        "ff_dim": _require_int(model, "ff_dim"),
    }
    for name, maximum in RUNTIME_LIMITS.items():
        if dimensions[name] > maximum:
            raise TrainingError(f"model.{name} exceeds the current runtime limit {maximum}")
    tokenizer_code = model.get("tokenizer_code", TOKENIZER_ASCII128_REPLACEMENT_V1)
    if not isinstance(tokenizer_code, int) or isinstance(tokenizer_code, bool):
        raise TrainingError("model.tokenizer_code must be an integer")
    validate_tokenizer(dimensions["vocab_size"], tokenizer_code)
    if tokenizer_code != TOKENIZER_ASCII128_REPLACEMENT_V1:
        raise TrainingError("the trainer currently requires native tokenizer code 1")
    if parameter_count(**dimensions) > MAX_PARAMETERS:
        raise TrainingError(f"model exceeds the current {MAX_PARAMETERS}-parameter runtime limit")

    steps = _require_int(training, "steps")
    if steps > 1_000_000:
        raise TrainingError("training.steps exceeds the bounded 1,000,000-update run limit")
    batch_size = _require_int(training, "batch_size")
    seed = training.get("seed", 77)
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0 or seed >= 2**63:
        raise TrainingError("training.seed must be an integer in [0, 2^63)")
    for key, default, minimum in (
        ("checkpoint_interval", steps, 1),
        ("evaluation_interval", steps, 1),
        ("evaluation_batches", 2, 1),
        ("threads", 1, 1),
    ):
        value = training.get(key, default)
        if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
            raise TrainingError(f"training.{key} must be an integer >= {minimum}")

    for key, default, minimum in (
        ("learning_rate", 0.002, 0.0),
        ("weight_decay", 0.01, 0.0),
        ("gradient_clip", 1.0, 0.0),
        ("minimum_learning_rate", 0.0, 0.0),
    ):
        value = training.get(key, default)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TrainingError(f"training.{key} must be a finite number")
        if not math.isfinite(float(value)) or value < minimum:
            raise TrainingError(f"training.{key} must be finite and >= {minimum}")
    if float(training.get("learning_rate", 0.002)) <= 0:
        raise TrainingError("training.learning_rate must be greater than zero")

    schedule = training.get("schedule", "constant")
    if schedule not in ("constant", "cosine"):
        raise TrainingError("training.schedule must be 'constant' or 'cosine'")
    warmup_steps = training.get("warmup_steps", 0)
    if not isinstance(warmup_steps, int) or isinstance(warmup_steps, bool) or warmup_steps < 0:
        raise TrainingError("training.warmup_steps must be an integer >= 0")
    schedule_total = training.get("schedule_total_steps", steps)
    if not isinstance(schedule_total, int) or isinstance(schedule_total, bool) or schedule_total < 1:
        raise TrainingError("training.schedule_total_steps must be an integer >= 1")
    if warmup_steps >= schedule_total and schedule == "cosine":
        raise TrainingError("cosine schedule requires warmup_steps < schedule_total_steps")
    if training.get("device", "auto") not in ("auto", "cpu", "cuda"):
        raise TrainingError("training.device must be 'auto', 'cpu', or 'cuda'")
    if not isinstance(training.get("allow_legacy_resume", False), bool):
        raise TrainingError("training.allow_legacy_resume must be boolean")
    return dimensions, training


def _manifest_records(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    if manifest.get("schema_version") != 1 or not isinstance(manifest.get("records"), list):
        raise TrainingError("dataset manifest must use schema_version 1 and contain records")
    if manifest.get("tokenizer_code") != TOKENIZER_ASCII128_REPLACEMENT_V1:
        raise TrainingError("dataset manifest must specify tokenizer_code 1")
    return manifest["records"]


def _check_current_use_hold(manifest_path: Path, manifest_sha256: str) -> None:
    """Fail closed when a dataset directory carries a current-use rights hold."""
    hold_path = manifest_path.parent / "CURRENT_USE_HOLD.json"
    if not hold_path.exists():
        return
    hold = _load_json(hold_path)
    if hold.get("schema_version") != 1:
        raise TrainingError(f"dataset rights hold has unsupported schema: {hold_path}")
    status = hold.get("status")
    if status == "cleared_for_training":
        approved_hashes = hold.get("cleared_manifest_sha256")
        if not isinstance(approved_hashes, list) or manifest_sha256.upper() not in {
            item.upper() for item in approved_hashes if isinstance(item, str)
        }:
            raise TrainingError("dataset rights hold does not clear this manifest SHA-256")
        review_record = hold.get("review_record")
        _project_relative_file(review_record, "dataset rights hold review_record")
        return
    held_hashes = hold.get("held_manifest_sha256")
    if not isinstance(held_hashes, dict) or manifest_sha256.upper() not in {
        item.upper() for item in held_hashes.values() if isinstance(item, str)
    }:
        raise TrainingError("manifest SHA-256 is not listed in the active dataset rights hold")
    reason = hold.get("reason")
    suffix = f": {reason}" if isinstance(reason, str) and reason.strip() else ""
    raise TrainingError(f"dataset is on current-use rights hold ({status!r}){suffix}")


def load_dataset(manifest_path: Path, context_len: int) -> tuple[dict[str, list[torch.Tensor]], str, dict[str, Any]]:
    manifest_path = manifest_path.resolve()
    manifest_bytes = manifest_path.read_bytes()
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest().upper()
    _check_current_use_hold(manifest_path, manifest_sha256)
    manifest = _load_json(manifest_path)
    records = _manifest_records(manifest)
    root = manifest_path.parent.resolve()
    loaded: dict[str, list[torch.Tensor]] = {"train": [], "validation": []}
    seen_paths: set[str] = set()
    seen_hashes: dict[str, str] = {}
    final_hashes: list[tuple[str, str]] = []
    summaries = {"train": [], "validation": [], "final_eval": []}
    loaded_bytes = 0

    for item in records:
        if not isinstance(item, dict):
            raise TrainingError("each dataset record must be a JSON object")
        split = item.get("split")
        if split not in SPLITS:
            raise TrainingError(f"unsupported dataset split {split!r}")
        relative_path = item.get("path")
        if not isinstance(relative_path, str) or not relative_path:
            raise TrainingError("each dataset record requires a non-empty relative path")
        if relative_path in seen_paths:
            raise TrainingError(f"duplicate manifest path {relative_path!r}")
        seen_paths.add(relative_path)
        for key in ("source_url", "author", "license", "rights_review"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise TrainingError(f"dataset record {relative_path!r} requires {key}")
        if split == "final_eval":
            if item["rights_review"] not in ("evaluation_only", "cleared_for_training"):
                raise TrainingError("final_eval records require explicit evaluation rights review")
            expected_sha = item.get("sha256")
            if not isinstance(expected_sha, str) or len(expected_sha) != 64:
                raise TrainingError(f"final_eval record {relative_path!r} requires a SHA-256 digest")
            try:
                bytes.fromhex(expected_sha)
            except ValueError as error:
                raise TrainingError(f"invalid SHA-256 digest for final_eval record {relative_path!r}") from error
            final_hashes.append((relative_path, expected_sha.lower()))
            summaries[split].append({"path": relative_path, "sha256": expected_sha.upper()})
            continue
        if item["rights_review"] != "cleared_for_training":
            raise TrainingError(f"{split} record {relative_path!r} is not cleared for training")
        expected_sha = item.get("sha256")
        if not isinstance(expected_sha, str) or len(expected_sha) != 64:
            raise TrainingError(f"dataset record {relative_path!r} requires a SHA-256 digest")
        try:
            bytes.fromhex(expected_sha)
        except ValueError as error:
            raise TrainingError(f"invalid SHA-256 digest for {relative_path!r}") from error
        source_path = (root / relative_path).resolve()
        try:
            source_path.relative_to(root)
        except ValueError as error:
            raise TrainingError(f"dataset path escapes manifest directory: {relative_path!r}") from error
        data = source_path.read_bytes()
        loaded_bytes += len(data)
        if loaded_bytes > MAX_DATASET_BYTES:
            raise TrainingError(f"training and validation data exceed the {MAX_DATASET_BYTES}-byte in-memory limit")
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha.lower() != expected_sha.lower():
            raise TrainingError(f"dataset SHA-256 mismatch for {relative_path!r}")
        if actual_sha in seen_hashes:
            raise TrainingError(
                f"exact duplicate dataset content in {relative_path!r} and {seen_hashes[actual_sha]!r}"
            )
        seen_hashes[actual_sha] = relative_path
        if len(data) < context_len + 1:
            raise TrainingError(f"dataset record {relative_path!r} is shorter than context_len + 1")
        token_ids = torch.frombuffer(bytearray(data), dtype=torch.uint8).to(torch.long)
        token_ids[token_ids >= 128] = 63
        loaded[split].append(token_ids)
        summaries[split].append({"path": relative_path, "sha256": actual_sha, "bytes": len(data)})

    if not loaded["train"] or not loaded["validation"]:
        raise TrainingError("dataset manifest needs at least one cleared train and validation file")
    for relative_path, digest in final_hashes:
        if digest in seen_hashes:
            raise TrainingError(
                f"final_eval content hash duplicates training or validation record {seen_hashes[digest]!r}"
            )
    return loaded, hashlib.sha256(manifest_bytes).hexdigest().upper(), summaries


def _batch(files: list[torch.Tensor], batch_size: int, context_len: int,
           generator: torch.Generator, device: torch.device) -> tuple[torch.Tensor, torch.Tensor]:
    selected = torch.randint(len(files), (batch_size,), generator=generator)
    xs: list[torch.Tensor] = []
    ys: list[torch.Tensor] = []
    for file_index in selected.tolist():
        tokens = files[file_index]
        start = int(torch.randint(len(tokens) - context_len, (1,), generator=generator).item())
        xs.append(tokens[start : start + context_len])
        ys.append(tokens[start + 1 : start + context_len + 1])
    return torch.stack(xs).to(device), torch.stack(ys).to(device)


def _cpu_tree(value: Any) -> Any:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu()
    if isinstance(value, dict):
        return {key: _cpu_tree(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_cpu_tree(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_cpu_tree(item) for item in value)
    return value


def atomic_torch_save(payload: dict[str, Any], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    os.close(descriptor)
    temporary_path = Path(temporary_name)
    try:
        torch.save(_cpu_tree(payload), temporary_path)
        with temporary_path.open("rb+") as stream:
            os.fsync(stream.fileno())
        os.replace(temporary_path, destination)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def _learning_rate(training: dict[str, Any], global_step: int) -> float:
    base = float(training.get("learning_rate", 0.002))
    minimum = float(training.get("minimum_learning_rate", 0.0))
    warmup = int(training.get("warmup_steps", 0))
    if warmup and global_step <= warmup:
        return base * global_step / warmup
    if training.get("schedule", "constant") == "constant":
        return base
    total = int(training.get("schedule_total_steps", 1))
    progress = min(1.0, max(0.0, (global_step - warmup) / (total - warmup)))
    return minimum + 0.5 * (base - minimum) * (1.0 + math.cos(math.pi * progress))


def _select_device(training: dict[str, Any]) -> torch.device:
    requested = training.get("device", "auto")
    if requested == "cuda" and not torch.cuda.is_available():
        raise TrainingError("CUDA/ROCm training was requested but torch.cuda.is_available() is false")
    if requested == "auto":
        requested = "cuda" if torch.cuda.is_available() else "cpu"
    return torch.device(requested)


def _evaluate(model: TeriLM, files: list[torch.Tensor], training: dict[str, Any],
              context_len: int, vocab_size: int, seed: int, device: torch.device) -> float:
    generator = torch.Generator(device="cpu").manual_seed(seed + 104729)
    losses = []
    model.eval()
    with torch.no_grad():
        for _ in range(int(training.get("evaluation_batches", 2))):
            x, y = _batch(files, int(training["batch_size"]), context_len, generator, device)
            logits = model(x)
            losses.append(F.cross_entropy(logits.reshape(-1, vocab_size), y.reshape(-1)).item())
    model.train()
    return sum(losses) / len(losses)


def run_training(config_path: str | Path, resume_override: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(config_path).resolve()
    config = _load_json(config_path)
    dimensions, training = validate_config(config)
    transition = _dataset_transition(config)
    base_dir = config_path.parent
    manifest_path = (base_dir / config.get("dataset_manifest", "")).resolve()
    if not config.get("dataset_manifest"):
        raise TrainingError("configuration requires dataset_manifest")
    datasets, manifest_sha, dataset_summary = load_dataset(manifest_path, dimensions["context_len"])
    output_path = (base_dir / config.get("output_checkpoint", "")).resolve()
    if not config.get("output_checkpoint"):
        raise TrainingError("configuration requires output_checkpoint")
    log_path = (base_dir / config.get("metrics_log", "training.jsonl")).resolve()
    resume_value = resume_override or config.get("resume_checkpoint")
    resume_path = (base_dir / resume_value).resolve() if resume_value else None
    protected_paths = {config_path, manifest_path}
    for split in ("train", "validation"):
        protected_paths.update((manifest_path.parent / item["path"]).resolve()
                               for item in dataset_summary[split])
    if output_path in protected_paths or log_path in protected_paths:
        raise TrainingError("checkpoint and metrics output paths must not overwrite configuration or dataset inputs")
    if output_path == log_path or (resume_path is not None and log_path == resume_path):
        raise TrainingError("checkpoint and metrics log must use different paths")
    parent_checkpoint_relative = None
    child_manifest_relative = None
    if transition is not None:
        if resume_path is None:
            raise TrainingError("dataset transition requires a parent resume checkpoint")
        _, parent_checkpoint_relative = _project_relative_file(
            str(resume_path.relative_to(ROOT)) if resume_path.is_relative_to(ROOT) else str(resume_path),
            "resume_checkpoint",
        )
        _, child_manifest_relative = _project_relative_file(
            str(manifest_path.relative_to(ROOT)) if manifest_path.is_relative_to(ROOT) else str(manifest_path),
            "dataset_manifest",
        )
        if output_path == resume_path:
            raise TrainingError("dataset transition requires a distinct output checkpoint path")
        if not output_path.is_relative_to(ROOT):
            raise TrainingError("dataset transition output_checkpoint must stay under the TERI project")
        if output_path.exists():
            raise TrainingError("dataset transition output checkpoint must be a new path")
        parent_checkpoint_hash = _sha256_file(resume_path)
        if parent_checkpoint_hash != transition["parent_checkpoint_sha256"]:
            raise TrainingError("parent checkpoint SHA-256 does not match dataset_transition declaration")
        parent_manifest_hash = _sha256_file(transition["parent_dataset_manifest"])
        if parent_manifest_hash != transition["parent_dataset_manifest_sha256"]:
            raise TrainingError("parent dataset manifest SHA-256 does not match its declared hash")
    if output_path.exists() and resume_path != output_path:
        raise TrainingError(f"output checkpoint already exists; choose a new path or resume into the same file: {output_path}")
    if output_path.exists() and resume_path is None:
        raise TrainingError(f"output checkpoint already exists; choose a new path or set resume_checkpoint: {output_path}")

    device = _select_device(training)
    torch.set_num_threads(int(training.get("threads", 1)))
    torch.manual_seed(int(training.get("seed", 77)))
    if device.type == "cuda":
        torch.cuda.manual_seed_all(int(training.get("seed", 77)))
    model = TeriLM(**dimensions).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=float(training.get("learning_rate", 0.002)),
        weight_decay=float(training.get("weight_decay", 0.01)),
    )
    batch_rng = torch.Generator(device="cpu").manual_seed(int(training.get("seed", 77)))
    starting_step = 0
    token_positions = 0
    history: list[dict[str, Any]] = []
    if resume_path:
        checkpoint = torch.load(resume_path, map_location="cpu", weights_only=True)
        if not isinstance(checkpoint, dict):
            raise TrainingError("resume checkpoint must contain a model state mapping")
        checkpoint_manifest_sha = checkpoint.get("dataset_manifest_sha256")
        if transition is not None:
            if not isinstance(checkpoint_manifest_sha, str) or checkpoint_manifest_sha.upper() != transition[
                "parent_dataset_manifest_sha256"
            ]:
                raise TrainingError(
                    "parent checkpoint dataset manifest SHA-256 does not match the declared parent manifest"
                )
        if checkpoint_manifest_sha is None and not training.get("allow_legacy_resume", False):
            raise TrainingError("legacy checkpoint resume requires training.allow_legacy_resume=true")
        if transition is None and checkpoint_manifest_sha is not None and checkpoint_manifest_sha != manifest_sha:
            raise TrainingError("resume checkpoint dataset manifest SHA-256 does not match this run")
        if not isinstance(checkpoint.get("model"), dict):
            raise TrainingError("resume checkpoint must contain a model state mapping")
        model.load_state_dict(checkpoint["model"], strict=True)
        if not isinstance(checkpoint.get("opt"), dict):
            raise TrainingError("resume checkpoint must contain optimizer state 'opt'")
        optimizer.load_state_dict(checkpoint["opt"])
        starting_step = int(checkpoint.get("step", 0))
        token_positions = int(checkpoint.get("token_positions", 0))
        history = list(checkpoint.get("history", []))
        if isinstance(checkpoint.get("batch_rng"), torch.Tensor):
            batch_rng.set_state(checkpoint["batch_rng"])
        if isinstance(checkpoint.get("rng"), torch.Tensor):
            torch.set_rng_state(checkpoint["rng"])
        cuda_rng = checkpoint.get("cuda_rng")
        if device.type == "cuda" and isinstance(cuda_rng, list):
            torch.cuda.set_rng_state_all(cuda_rng)

    manifest_basename = str(manifest_path.relative_to(base_dir)) if manifest_path.is_relative_to(base_dir) else str(manifest_path)
    dimensions.update({"parameter_count": parameter_count(**dimensions)})
    runtime = {
        "device": str(device),
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "rocm_version": torch.version.hip,
        "dataset_manifest_sha256": manifest_sha,
        "dataset_manifest": manifest_basename,
        "dataset_files": dataset_summary,
        "starting_step": starting_step,
    }
    started = time.perf_counter()
    last_train_loss = None
    last_validation_loss = None
    model.train()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8", newline="\n") as log:
        for update in range(1, int(training["steps"]) + 1):
            global_step = starting_step + update
            lr = _learning_rate(training, global_step)
            for group in optimizer.param_groups:
                group["lr"] = lr
            x, y = _batch(datasets["train"], int(training["batch_size"]),
                          dimensions["context_len"], batch_rng, device)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, dimensions["vocab_size"]), y.reshape(-1))
            if not bool(torch.isfinite(loss)):
                raise TrainingError(f"non-finite training loss at step {global_step}")
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            gradient_clip = float(training.get("gradient_clip", 1.0))
            if gradient_clip > 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), gradient_clip, error_if_nonfinite=True)
            optimizer.step()
            last_train_loss = float(loss.detach().cpu().item())
            token_positions += int(training["batch_size"]) * dimensions["context_len"]
            record: dict[str, Any] = {
                "step": global_step,
                "train_loss": last_train_loss,
                "learning_rate": lr,
                "input_token_positions": token_positions,
            }
            if global_step % int(training.get("evaluation_interval", training["steps"])) == 0 or update == training["steps"]:
                last_validation_loss = _evaluate(
                    model, datasets["validation"], training, dimensions["context_len"],
                    dimensions["vocab_size"], int(training.get("seed", 77)), device,
                )
                record["validation_loss"] = last_validation_loss
            history.append(record)
            log.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
            log.flush()
            if global_step % int(training.get("checkpoint_interval", training["steps"])) == 0 or update == training["steps"]:
                checkpoint_payload = {
                    "format": "TERITrainingCheckpointV1",
                    "step": global_step,
                    "token_positions": token_positions,
                    "model": model.state_dict(),
                    "opt": optimizer.state_dict(),
                    "rng": torch.get_rng_state(),
                    "cuda_rng": torch.cuda.get_rng_state_all() if device.type == "cuda" else None,
                    "batch_rng": batch_rng.get_state(),
                    "history": history,
                    "dataset_manifest_sha256": manifest_sha,
                    "dataset_manifest": manifest_basename,
                    "tokenizer_code": TOKENIZER_ASCII128_REPLACEMENT_V1,
                    "dimensions": dimensions,
                    "training_configuration": config,
                }
                if transition is not None:
                    checkpoint_payload["dataset_transition"] = {
                        "parent_checkpoint": parent_checkpoint_relative,
                        "parent_checkpoint_sha256": transition["parent_checkpoint_sha256"],
                        "parent_dataset_manifest": transition["parent_dataset_manifest_relative"],
                        "parent_dataset_manifest_sha256": transition["parent_dataset_manifest_sha256"],
                        "child_dataset_manifest": child_manifest_relative,
                        "child_dataset_manifest_sha256": manifest_sha,
                        "rationale": transition["rationale"],
                        "evidence_path": transition["evidence_relative"],
                    }
                atomic_torch_save(checkpoint_payload, output_path)
    elapsed = time.perf_counter() - started
    return {
        "status": "completed",
        "checkpoint": str(output_path),
        "step": starting_step + int(training["steps"]),
        "token_positions": token_positions,
        "parameters": dimensions["parameter_count"],
        "last_train_loss": last_train_loss,
        "last_validation_loss": last_validation_loss,
        "elapsed_seconds": elapsed,
        "runtime": runtime,
        "checkpoint_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest().upper(),
        "metrics_log": str(log_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--resume", type=Path, help="Resume from an explicit checkpoint path")
    args = parser.parse_args(argv)
    result = run_training(args.config, args.resume)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

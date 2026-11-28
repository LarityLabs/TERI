#!/usr/bin/env python3
"""Score a clean-room checkpoint, optionally alongside historical TERRY, on final_eval only."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.teri_training import TeriLM


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def dimensions_from_state(state: dict[str, torch.Tensor]) -> dict[str, int]:
    required = {"e", "pos", "q.weight", "k.weight", "v.weight", "o.weight",
                "f.weight", "f.bias", "g.weight", "g.bias", "out.weight", "out.bias"}
    if set(state) != required or any(not isinstance(value, torch.Tensor) for value in state.values()):
        raise ValueError("checkpoint model state does not match TERIModel architecture 1")
    dimensions = {
        "vocab_size": int(state["e"].shape[0]),
        "embed_dim": int(state["e"].shape[1]),
        "context_len": int(state["pos"].shape[0]),
        "ff_dim": int(state["f.weight"].shape[0]),
    }
    expected = {
        "pos": (dimensions["context_len"], dimensions["embed_dim"]),
        "q.weight": (dimensions["embed_dim"], dimensions["embed_dim"]),
        "k.weight": (dimensions["embed_dim"], dimensions["embed_dim"]),
        "v.weight": (dimensions["embed_dim"], dimensions["embed_dim"]),
        "o.weight": (dimensions["embed_dim"], dimensions["embed_dim"]),
        "f.weight": (dimensions["ff_dim"], dimensions["embed_dim"]),
        "f.bias": (dimensions["ff_dim"],),
        "g.weight": (dimensions["embed_dim"], dimensions["ff_dim"]),
        "g.bias": (dimensions["embed_dim"],),
        "out.weight": (dimensions["vocab_size"], dimensions["embed_dim"]),
        "out.bias": (dimensions["vocab_size"],),
    }
    for name, shape in expected.items():
        if tuple(state[name].shape) != shape:
            raise ValueError(f"checkpoint tensor {name} has shape {tuple(state[name].shape)}, expected {shape}")
    return dimensions


def load_checkpoint(path: Path) -> tuple[dict[str, Any], TeriLM, dict[str, int]]:
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("model"), dict):
        raise ValueError(f"{path} is not a TERI checkpoint")
    state = checkpoint["model"]
    dimensions = dimensions_from_state(state)
    model = TeriLM(**dimensions)
    model.load_state_dict(state, strict=True)
    model.eval()
    return checkpoint, model, dimensions


def final_files(manifest_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    manifest_path = manifest_path.resolve()
    manifest_bytes = manifest_path.read_bytes()
    manifest = read_json(manifest_path)
    if manifest.get("schema_version") != 1 or not isinstance(manifest.get("records"), list):
        raise ValueError("dataset manifest must use schema_version 1 and contain records")
    records = manifest["records"]
    seen: dict[str, str] = {}
    selected: list[dict[str, Any]] = []
    for item in records:
        if not isinstance(item, dict) or item.get("split") not in {"train", "validation", "final_eval"}:
            raise ValueError("dataset manifest contains a malformed record or split")
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError("every manifest record requires a SHA-256 digest")
        try:
            bytes.fromhex(digest)
        except ValueError as error:
            raise ValueError("manifest contains an invalid SHA-256 digest") from error
        normalized = digest.upper()
        previous = seen.get(normalized)
        if previous is not None:
            raise ValueError(f"manifest hash overlap: {previous!r} and {item.get('path')!r}")
        seen[normalized] = str(item.get("path"))
        if item["split"] != "final_eval":
            continue
        if item.get("rights_review") not in {"evaluation_only", "cleared_for_training"}:
            raise ValueError("final_eval records require an explicit evaluation rights review")
        relative = item.get("path")
        if not isinstance(relative, str) or not relative:
            raise ValueError("final_eval record requires a relative path")
        path = (manifest_path.parent / relative).resolve()
        try:
            path.relative_to(manifest_path.parent.resolve())
        except ValueError as error:
            raise ValueError(f"final_eval path escapes manifest directory: {relative!r}") from error
        data = path.read_bytes()
        if sha256(data) != normalized:
            raise ValueError(f"final_eval SHA-256 mismatch for {relative!r}")
        if len(data) < 2:
            raise ValueError(f"final_eval record is empty or too short: {relative!r}")
        selected.append({"path": relative, "sha256": normalized, "bytes": data})
    if not selected:
        raise ValueError("dataset manifest has no final_eval records")
    return manifest, selected, sha256(manifest_bytes)


@torch.inference_mode()
def score(model: TeriLM, dimensions: dict[str, int], records: list[dict[str, Any]], batch_size: int = 128) -> dict[str, Any]:
    context_len = dimensions["context_len"]
    vocab_size = dimensions["vocab_size"]
    total_loss = 0.0
    token_count = 0
    per_record: list[dict[str, Any]] = []
    for record in records:
        data = record["bytes"]
        tokens = bytearray(data)
        non_ascii = sum(value >= 128 for value in tokens)
        tokens = [value if value < 128 else 63 for value in tokens]
        if any(value >= vocab_size for value in tokens):
            raise ValueError("evaluation token is outside the model vocabulary")
        record_loss = 0.0
        record_count = 0
        starts = range(context_len, len(tokens))
        starts = list(starts)
        for offset in range(0, len(starts), batch_size):
            positions = starts[offset : offset + batch_size]
            x = torch.tensor([tokens[pos - context_len : pos] for pos in positions], dtype=torch.long)
            y = torch.tensor([tokens[pos] for pos in positions], dtype=torch.long)
            logits = model(x)[:, -1, :]
            batch_loss = float(F.cross_entropy(logits, y, reduction="sum").item())
            if not math.isfinite(batch_loss):
                raise ValueError("non-finite evaluation loss")
            record_loss += batch_loss
            record_count += len(positions)
        if not record_count:
            raise ValueError(f"final_eval record must exceed context_len ({context_len}): {record['path']}")
        total_loss += record_loss
        token_count += record_count
        per_record.append({
            "path": record["path"],
            "sha256": record["sha256"],
            "bytes": len(data),
            "scored_next_tokens": record_count,
            "replaced_non_ascii_bytes": non_ascii,
            "mean_negative_log_likelihood_nats_per_token": record_loss / record_count,
        })
    mean_loss = total_loss / token_count
    return {
        "scored_next_tokens": token_count,
        "mean_negative_log_likelihood_nats_per_token": mean_loss,
        "mean_bits_per_token": mean_loss / math.log(2),
        "per_record": per_record,
    }


def compare(manifest_path: Path, clean_path: Path, historical_path: Path | None = None) -> dict[str, Any]:
    manifest, records, manifest_sha = final_files(manifest_path)
    clean_checkpoint, clean_model, clean_dims = load_checkpoint(clean_path)
    if clean_checkpoint.get("dataset_manifest_sha256", "").upper() != manifest_sha:
        raise ValueError("clean checkpoint was not trained against this dataset manifest")
    if clean_checkpoint.get("training_configuration", {}).get("resume_checkpoint"):
        raise ValueError("clean checkpoint configuration declares a resume source; expected a fresh random-init run")
    if int(clean_checkpoint.get("step", 0)) <= 0:
        raise ValueError("clean checkpoint has no training steps")
    historical_result = None
    if historical_path is not None:
        historical_checkpoint, historical_model, historical_dims = load_checkpoint(historical_path)
        if clean_dims != historical_dims:
            raise ValueError(f"model dimensions differ; comparison is not like-for-like: {clean_dims} vs {historical_dims}")
        historical_result = {
            "checkpoint_sha256": sha256(historical_path.read_bytes()),
            "checkpoint_step": historical_checkpoint.get("step"),
            "role": "comparison-only historical evidence; never loaded into clean-room training",
            "score": score(historical_model, historical_dims, records),
        }
    context_len = clean_dims["context_len"]
    return {
        "schema_version": 1,
        "status": "scored",
        "scope": "final_eval only; train and validation files were not opened by this evaluator",
        "dataset": {
            "dataset_id": manifest.get("dataset_id"),
            "manifest_sha256": manifest_sha,
            "final_eval_record_count": len(records),
            "final_eval_records": [{"path": r["path"], "sha256": r["sha256"], "bytes": len(r["bytes"])} for r in records],
        },
        "evaluation": {
            "context_len": context_len,
            "tokenizer": "ASCII-128; bytes >= 128 replaced by '?' (63)",
            "input_positions_before_scoring_each_record": context_len,
            "cleanroom": {
                "checkpoint_sha256": sha256(clean_path.read_bytes()),
                "checkpoint_step": int(clean_checkpoint["step"]),
                "training_manifest_sha256": clean_checkpoint["dataset_manifest_sha256"],
                "fresh_random_init_declared": True,
                "score": score(clean_model, clean_dims, records),
            },
            "historical_tery": historical_result,
        },
        "limitations": [
            "A small synthetic evaluation set is a bounded character-level comparison, not evidence of broad language capability.",
            "The score applies only to the listed final_eval bytes and model context/tokenizer.",
            "The declared fresh initialization is checked from the clean checkpoint's recorded run configuration; it is not a cryptographic attestation of the training process.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--clean-checkpoint", required=True, type=Path)
    parser.add_argument("--historical-checkpoint", type=Path,
                        help="optional comparison-only checkpoint; never included in TERI clean-room releases")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = compare(args.manifest, args.clean_checkpoint, args.historical_checkpoint)
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

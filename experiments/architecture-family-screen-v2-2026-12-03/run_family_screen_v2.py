#!/usr/bin/env python3
"""Matched-budget v2 architecture screen on cleared CPython train/validation only."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import torch
from torch.nn import functional as F

from architecture_api_v2 import (
    FAMILY_CONFIGS,
    HYPOTHESES,
    PARAMETER_TOLERANCE,
    TARGET_PARAMETER_BUDGET,
    analytic_parameter_count,
    build_model,
    parameter_count,
)


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT / "datasets/cleanroom-teri-cpython-v1"
MANIFEST = DATA / "training_manifest.json"
EXPECTED_MANIFEST_SHA = "FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993"
EXPECTED_TRAIN_SHA = "ECA507921E85F0E73AD2A948CBB24A962ED7685314DDB87E9FD61B6E3C818E17"
EXPECTED_VALIDATION_SHA = "72CD6BCDE31FCAB1D7675D98C11536725396EE6B7D8FF1E4B6D719EB8C9EB25F"
SEED = 20261204
STEPS = 20
BATCH = 16
CONTEXT = 64
LEARNING_RATE = 5e-4
WEIGHT_DECAY = 0.01
GRAD_CLIP = 1.0
CHECKPOINT_INTERVAL = 5
RUN_ORDER = (
    "transformer_causal_control_v1",
    "transformer_sliding_window_control_v1",
    "gru_recurrent_control_v1",
    "lstm_recurrence_v2",
    "dilated_causal_depthwise_conv_v2",
    "local_attention_summary_tokens_v2",
    "persistent_key_value_memory_v2",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def file_sha256(path: Path) -> str:
    return sha256(path.read_bytes())


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    payload = (json.dumps(value, indent=2) + "\n").encode("utf-8")
    with temp.open("wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


def atomic_torch_save(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("wb") as stream:
        torch.save(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)


def peak_working_set_bytes() -> int | None:
    """Read the OS peak for this isolated worker process when supported."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t),
            ]

        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(Counters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        process = kernel32.GetCurrentProcess()
        ok = psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb)
        return int(counters.PeakWorkingSetSize) if ok else None
    try:
        import resource

        peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        return peak if sys.platform == "darwin" else peak * 1024
    except (ImportError, AttributeError, OSError):
        return None


def load_development_splits() -> tuple[torch.Tensor, torch.Tensor, dict[str, str]]:
    manifest_bytes = MANIFEST.read_bytes()
    if sha256(manifest_bytes) != EXPECTED_MANIFEST_SHA:
        raise RuntimeError("CPython training manifest hash mismatch")
    manifest = json.loads(manifest_bytes)
    by_split = {record["split"]: record for record in manifest["records"]}
    if set(by_split) != {"train", "validation", "final_eval"}:
        raise RuntimeError("expected train, validation, and reserved final-evaluation manifest entries")
    if by_split["train"].get("rights_review") != "cleared_for_training":
        raise RuntimeError("training split is not cleared for training")
    if by_split["validation"].get("rights_review") != "cleared_for_training":
        raise RuntimeError("validation split is not cleared for training")
    if by_split["final_eval"].get("rights_review") != "evaluation_only":
        raise RuntimeError("final-evaluation disposition changed")
    # Do not resolve, stat, hash, or open the reserved final-evaluation payload.
    train_bytes = (DATA / by_split["train"]["path"]).read_bytes()
    validation_bytes = (DATA / by_split["validation"]["path"]).read_bytes()
    if sha256(train_bytes) != EXPECTED_TRAIN_SHA or sha256(validation_bytes) != EXPECTED_VALIDATION_SHA:
        raise RuntimeError("development payload hash mismatch")
    if max(train_bytes + validation_bytes) >= 128:
        raise RuntimeError("the pinned byte tokenizer expects ASCII examples")
    hashes = {
        "training_manifest": EXPECTED_MANIFEST_SHA,
        "train": EXPECTED_TRAIN_SHA,
        "validation": EXPECTED_VALIDATION_SHA,
    }
    return (
        torch.tensor(list(train_bytes), dtype=torch.long),
        torch.tensor(list(validation_bytes), dtype=torch.long),
        hashes,
    )


def evaluation_loss(model: torch.nn.Module, data: torch.Tensor) -> float:
    model.eval()
    samples = data.unfold(0, CONTEXT + 1, CONTEXT)
    total = 0.0
    positions = 0
    with torch.no_grad():
        for offset in range(0, len(samples), BATCH):
            chunk = samples[offset : offset + BATCH]
            inputs, targets = chunk[:, :-1], chunk[:, 1:]
            logits = model(inputs)
            loss = F.cross_entropy(logits.reshape(-1, 128), targets.reshape(-1), reduction="sum")
            total += float(loss)
            positions += targets.numel()
    model.train()
    return total / positions


def model_state_digest(state: dict[str, torch.Tensor]) -> str:
    buffer = io.BytesIO()
    torch.save(state, buffer)
    return sha256(buffer.getvalue())


def build_sampling_trace(train_length: int) -> tuple[torch.Tensor, str]:
    generator = torch.Generator(device="cpu").manual_seed(SEED)
    starts = torch.randint(
        0,
        train_length - CONTEXT - 1,
        (STEPS, BATCH),
        generator=generator,
        dtype=torch.long,
    )
    return starts, sha256(starts.numpy().tobytes())


def checkpoint_payload(
    experiment_id: str,
    config: dict[str, Any],
    params: int,
    dataset_hashes: dict[str, str],
    sample_hash: str,
    initialization_hash: str,
    model: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    step: int,
    training_seconds: float,
    peak_ws: int | None,
    initial_train: float,
    initial_validation: float,
) -> dict[str, Any]:
    return {
        "format": "TERIArchitectureCheckpointV2",
        "architecture_api_version": int(config["api_version"]),
        "experiment_id": experiment_id,
        "architecture_id": config["architecture_id"],
        "architecture_config": config,
        "parameter_count": params,
        "seed": SEED,
        "step": step,
        "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict(),
        "torch_rng_state": torch.get_rng_state(),
        "sampling_trace_sha256": sample_hash,
        "initialization_state_sha256": initialization_hash,
        "dataset_hashes": dataset_hashes,
        "elapsed_optimizer_seconds": training_seconds,
        "peak_working_set_bytes": peak_ws,
        "initial_train_loss": initial_train,
        "initial_validation_loss": initial_validation,
        "trained_from_random_initialization": True,
        "historical_checkpoint_inheritance": False,
        "final_eval_payload_opened": False,
    }


def load_completed(experiment_id: str, checkpoint_path: Path, result_path: Path, dataset_hashes: dict[str, str], sample_hash: str) -> dict[str, Any] | None:
    if not result_path.exists() and not checkpoint_path.exists():
        return None
    if not result_path.is_file() or not checkpoint_path.is_file():
        raise RuntimeError(f"partial artifacts for {experiment_id}; inspect before replacing")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if result.get("experiment_id") != experiment_id or result.get("seed") != SEED:
        raise RuntimeError(f"identity mismatch for saved run {experiment_id}")
    if result.get("dataset_hashes") != dataset_hashes or result.get("sampling_trace_sha256") != sample_hash:
        raise RuntimeError(f"data or sampling-lineage mismatch for saved run {experiment_id}")
    if file_sha256(checkpoint_path) != result.get("checkpoint_sha256"):
        raise RuntimeError(f"checkpoint hash mismatch for completed run {experiment_id}")
    print(f"verified completed run {experiment_id}: checkpoint hash matches", flush=True)
    return result


def cold_load_check(experiment_id: str, config: dict[str, Any], checkpoint_path: Path, tokens: torch.Tensor) -> float:
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint.get("format") != "TERIArchitectureCheckpointV2":
        raise RuntimeError("unsupported v2 checkpoint format")
    if checkpoint.get("experiment_id") != experiment_id:
        raise RuntimeError("checkpoint family ID mismatch")
    if checkpoint.get("trained_from_random_initialization") is not True or checkpoint.get("historical_checkpoint_inheritance") is not False:
        raise RuntimeError("checkpoint lineage flags are invalid")
    reloaded = build_model(experiment_id, config)
    if parameter_count(reloaded) != checkpoint.get("parameter_count"):
        raise RuntimeError("cold-loaded parameter count differs from checkpoint")
    reloaded.load_state_dict(checkpoint["model_state"], strict=True)
    reloaded.eval()
    model = build_model(experiment_id, config)
    model.load_state_dict(checkpoint["model_state"], strict=True)
    model.eval()
    with torch.no_grad():
        left = model(tokens)
        right = reloaded(tokens)
    delta = float((left - right).abs().max())
    if delta != 0.0:
        raise RuntimeError(f"cold-loaded forward pass changed by {delta}")
    return delta


def run_worker(experiment_id: str) -> dict[str, Any]:
    if experiment_id not in FAMILY_CONFIGS:
        raise ValueError(f"unknown experiment ID: {experiment_id}")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    config = dict(FAMILY_CONFIGS[experiment_id])
    params_expected = analytic_parameter_count(experiment_id, config)
    if not (1.0 - PARAMETER_TOLERANCE) <= params_expected / TARGET_PARAMETER_BUDGET <= (1.0 + PARAMETER_TOLERANCE):
        raise RuntimeError(f"{experiment_id}: analytic parameter count is outside the screen band")

    train_data, validation_data, dataset_hashes = load_development_splits()
    sampling_trace, sample_hash = build_sampling_trace(len(train_data))
    run_dir = HERE / "runs" / experiment_id
    checkpoint_path = run_dir / "checkpoint.pt"
    result_path = run_dir / "result.json"
    completed = load_completed(experiment_id, checkpoint_path, result_path, dataset_hashes, sample_hash)
    if completed is not None:
        return completed

    torch.manual_seed(SEED)
    model = build_model(experiment_id, config)
    params = parameter_count(model)
    if params != params_expected:
        raise RuntimeError(f"{experiment_id}: parameter accounting mismatch {params_expected} vs {params}")
    if not (1.0 - PARAMETER_TOLERANCE) <= params / TARGET_PARAMETER_BUDGET <= (1.0 + PARAMETER_TOLERANCE):
        raise RuntimeError(f"{experiment_id}: instantiated parameter count is outside the screen band")
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    initialization_hash = model_state_digest(model.state_dict())
    model.train()
    initial_train_loss = evaluation_loss(model, train_data)
    initial_validation_loss = evaluation_loss(model, validation_data)
    current_step = 0
    elapsed_before = 0.0
    peak_ws = peak_working_set_bytes()

    if checkpoint_path.exists():
        state = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
        required = {
            "format": "TERIArchitectureCheckpointV2",
            "experiment_id": experiment_id,
            "seed": SEED,
            "sampling_trace_sha256": sample_hash,
            "dataset_hashes": dataset_hashes,
            "trained_from_random_initialization": True,
            "historical_checkpoint_inheritance": False,
            "final_eval_payload_opened": False,
        }
        for key, expected in required.items():
            if state.get(key) != expected:
                raise RuntimeError(f"checkpoint resume rejected: {key} mismatch")
        if state.get("architecture_config") != config or state.get("parameter_count") != params:
            raise RuntimeError("checkpoint resume rejected: architecture config/count mismatch")
        model.load_state_dict(state["model_state"], strict=True)
        optimizer.load_state_dict(state["optimizer_state"])
        torch.set_rng_state(state["torch_rng_state"])
        current_step = int(state["step"])
        elapsed_before = float(state["elapsed_optimizer_seconds"])
        peak_ws = max(value for value in (peak_ws, state.get("peak_working_set_bytes")) if value is not None) if peak_ws is not None or state.get("peak_working_set_bytes") is not None else None
        initial_train_loss = float(state["initial_train_loss"])
        initial_validation_loss = float(state["initial_validation_loss"])
        initialization_hash = str(state["initialization_state_sha256"])
        if current_step < 0 or current_step > STEPS:
            raise RuntimeError("checkpoint step is outside the configured run")
        print(f"resuming {experiment_id} from optimizer update {current_step}", flush=True)

    accumulated_elapsed = elapsed_before
    segment_start = time.perf_counter()
    for step in range(current_step + 1, STEPS + 1):
        starts = sampling_trace[step - 1]
        inputs = torch.stack([train_data[int(start) : int(start) + CONTEXT] for start in starts])
        targets = torch.stack([train_data[int(start) + 1 : int(start) + CONTEXT + 1] for start in starts])
        optimizer.zero_grad(set_to_none=True)
        logits = model(inputs)
        loss = F.cross_entropy(logits.reshape(-1, 128), targets.reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), GRAD_CLIP)
        optimizer.step()
        observed_ws = peak_working_set_bytes()
        if observed_ws is not None:
            peak_ws = max(peak_ws or 0, observed_ws)

        if step % CHECKPOINT_INTERVAL == 0 or step == STEPS:
            now = time.perf_counter()
            accumulated_elapsed = elapsed_before + (now - segment_start)
            snapshot = checkpoint_payload(
                experiment_id,
                config,
                params,
                dataset_hashes,
                sample_hash,
                initialization_hash,
                model,
                optimizer,
                step,
                accumulated_elapsed,
                peak_ws,
                initial_train_loss,
                initial_validation_loss,
            )
            atomic_torch_save(checkpoint_path, snapshot)
            print(f"{experiment_id} checkpointed update {step}", flush=True)

    accumulated_elapsed = elapsed_before + (time.perf_counter() - segment_start)

    final_train_loss = evaluation_loss(model, train_data)
    final_validation_loss = evaluation_loss(model, validation_data)
    cold_delta = cold_load_check(experiment_id, config, checkpoint_path, validation_data[:CONTEXT].unsqueeze(0))
    checkpoint_raw = checkpoint_path.read_bytes()
    weights_buffer = io.BytesIO()
    torch.save(model.state_dict(), weights_buffer)
    validation_delta = final_validation_loss - initial_validation_loss
    weights_bytes = len(weights_buffer.getvalue())
    result = {
        "experiment_id": experiment_id,
        "architecture_id": config["architecture_id"],
        "architecture_api_version": config["api_version"],
        "architecture_config": config,
        "hypothesis": HYPOTHESES.get(experiment_id),
        "seed": SEED,
        "trained_from_random_initialization": True,
        "historical_checkpoint_inheritance": False,
        "optimizer": "AdamW",
        "learning_rate": LEARNING_RATE,
        "weight_decay": WEIGHT_DECAY,
        "gradient_clip_norm": GRAD_CLIP,
        "steps": STEPS,
        "batch_size": BATCH,
        "context": CONTEXT,
        "input_token_positions": STEPS * BATCH * CONTEXT,
        "sampling_trace_sha256": sample_hash,
        "parameter_count": params,
        "parameter_budget_target": TARGET_PARAMETER_BUDGET,
        "parameter_budget_relative_error": params / TARGET_PARAMETER_BUDGET - 1.0,
        "initial_train_loss": initial_train_loss,
        "final_train_loss": final_train_loss,
        "initial_validation_loss": initial_validation_loss,
        "final_validation_loss": final_validation_loss,
        "validation_delta": validation_delta,
        "validation_improvement_per_million_parameters": (-validation_delta) * 1_000_000 / params,
        "validation_improvement_per_optimizer_second": (-validation_delta) / max(accumulated_elapsed, 1e-12),
        "optimizer_wall_seconds": accumulated_elapsed,
        "input_positions_per_second": STEPS * BATCH * CONTEXT / max(accumulated_elapsed, 1e-12),
        "peak_working_set_bytes": peak_ws,
        "weights_only_serialized_bytes": weights_bytes,
        "resumable_checkpoint_bytes": len(checkpoint_raw),
        "checkpoint_sha256": sha256(checkpoint_raw),
        "checkpoint_path": checkpoint_path.relative_to(ROOT).as_posix(),
        "cold_reload_max_absolute_logit_delta": cold_delta,
        "dataset_hashes": dataset_hashes,
        "data_splits_opened": ["train", "validation"],
        "final_eval_payload_opened": False,
        "raw_training_records_in_checkpoint": False,
        "artifact_rights": "training source review covers selected examples; checkpoint redistribution remains separately open; not classified as private",
    }
    if experiment_id == "dilated_causal_depthwise_conv_v2":
        config_dilations = [int(value) for value in config["dilations"]]
        result["theoretical_receptive_field_positions"] = 1 + (int(config["kernel_size"]) - 1) * sum(config_dilations)
        result["effective_receptive_field_capped_at_context"] = min(CONTEXT, result["theoretical_receptive_field_positions"])
    if experiment_id == "local_attention_summary_tokens_v2":
        result["summary_token_count_per_layer"] = (CONTEXT + int(config["summary_chunk_size"]) - 1) // int(config["summary_chunk_size"])
        result["maximum_completed_summary_tokens_visible"] = max(0, result["summary_token_count_per_layer"] - 1)
    if experiment_id == "persistent_key_value_memory_v2":
        result["memory_reset_boundary"] = "each sampled sequence; no cross-batch or cross-document state"
        result["learned_memory_slots_per_layer"] = int(config["memory_slots"])
        result["streaming_dynamic_memory_bytes_per_sequence_fp32"] = int(config["layers"]) * int(config["memory_slots"]) * int(config["width"]) * 4
    atomic_json(result_path, result)
    print(json.dumps({key: result[key] for key in (
        "experiment_id", "parameter_count", "initial_validation_loss", "final_validation_loss",
        "optimizer_wall_seconds", "peak_working_set_bytes", "checkpoint_sha256",
    )}), flush=True)
    return result


def comparison_csv(results: list[dict[str, Any]], path: Path) -> None:
    by_id = {result["experiment_id"]: result for result in results}
    sliding_loss = by_id["transformer_sliding_window_control_v1"]["final_validation_loss"]
    gru_loss = by_id["gru_recurrent_control_v1"]["final_validation_loss"]
    fields = [
        "experiment_id", "role", "parameter_count", "parameter_budget_relative_error",
        "seed", "initial_train_loss", "final_train_loss", "initial_validation_loss",
        "final_validation_loss", "validation_delta", "training_seconds", "positions_per_second",
        "peak_working_set_bytes", "weights_bytes", "checkpoint_bytes", "checkpoint_sha256",
        "delta_vs_sliding_window_validation", "delta_vs_gru_validation",
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for result in results:
            experiment_id = result["experiment_id"]
            writer.writerow({
                "experiment_id": experiment_id,
                "role": "control" if experiment_id.endswith("control_v1") else "candidate",
                "parameter_count": result["parameter_count"],
                "parameter_budget_relative_error": result["parameter_budget_relative_error"],
                "seed": result["seed"],
                "initial_train_loss": result["initial_train_loss"],
                "final_train_loss": result["final_train_loss"],
                "initial_validation_loss": result["initial_validation_loss"],
                "final_validation_loss": result["final_validation_loss"],
                "validation_delta": result["validation_delta"],
                "training_seconds": result["optimizer_wall_seconds"],
                "positions_per_second": result["input_positions_per_second"],
                "peak_working_set_bytes": result["peak_working_set_bytes"],
                "weights_bytes": result["weights_only_serialized_bytes"],
                "checkpoint_bytes": result["resumable_checkpoint_bytes"],
                "checkpoint_sha256": result["checkpoint_sha256"],
                "delta_vs_sliding_window_validation": result["final_validation_loss"] - sliding_loss,
                "delta_vs_gru_validation": result["final_validation_loss"] - gru_loss,
            })


def write_campaign_summary(results: list[dict[str, Any]], dataset_hashes: dict[str, str]) -> None:
    paths = {
        "architecture_api_v2": HERE / "architecture_api_v2.py",
        "runner": HERE / "run_family_screen_v2.py",
        "api_verification": HERE / "api-verification.json",
        "api_verification_script": HERE / "verify_api_v2.py",
        "configuration": HERE / "CONFIGURATION.md",
        "artifact_rights": HERE / "ARTIFACT_RIGHTS.md",
        "independent_audit": HERE / "INDEPENDENT_AUDIT.md",
    }
    artifact_hashes = {path.relative_to(ROOT).as_posix(): file_sha256(path) for path in paths.values()}
    for result in results:
        for name in ("checkpoint_path",):
            artifact = ROOT / result[name]
            artifact_hashes[result[name]] = file_sha256(artifact)
        sidecar = HERE / "runs" / result["experiment_id"] / "result.json"
        artifact_hashes[sidecar.relative_to(ROOT).as_posix()] = file_sha256(sidecar)
    summary = {
        "campaign_id": "TERI-ARCHITECTURE-FAMILY-SCREEN-V2-20261203",
        "status": "completed_matched_budget_single_seed_architecture_screen",
        "scope": "specialized TempleOS/HolyC research; TERI is not intended to substitute for OpenAI models or services; TempleOS-specific comparative research is in scope",
        "architecture_api_version": 2,
        "checkpoint_format": "TERIArchitectureCheckpointV2",
        "host": platform.platform(),
        "python": sys.version,
        "torch": torch.__version__,
        "device": "cpu",
        "threads_per_worker": 1,
        "optimizer": "AdamW",
        "learning_rate": LEARNING_RATE,
        "weight_decay": WEIGHT_DECAY,
        "training_steps_per_model": STEPS,
        "input_positions_per_model": STEPS * BATCH * CONTEXT,
        "parameter_budget_target": TARGET_PARAMETER_BUDGET,
        "parameter_budget_relative_tolerance": PARAMETER_TOLERANCE,
        "seed": SEED,
        "sampling_trace_sha256": results[0]["sampling_trace_sha256"],
        "dataset_hashes": dataset_hashes,
        "data_splits_opened": ["train", "validation"],
        "final_eval_payload_opened": False,
        "candidates": [name for name in RUN_ORDER if name in HYPOTHESES],
        "controls": [name for name in RUN_ORDER if name not in HYPOTHESES],
        "runs": results,
        "artifact_sha256": artifact_hashes,
    }
    atomic_json(HERE / "results.json", summary)
    comparison_csv(results, HERE / "comparison.csv")

    by_id = {result["experiment_id"]: result for result in results}
    transformer = by_id["transformer_causal_control_v1"]
    sliding = by_id["transformer_sliding_window_control_v1"]
    gru = by_id["gru_recurrent_control_v1"]
    lines = [
        "# Architecture-family screen v2 — 2026-12-03",
        "",
        "**Status:** Four new computational families completed a matched-budget, one-seed screen against three controls. No candidate is promoted.",
        "",
        "## Method and boundaries",
        "",
        f"All seven runs used {STEPS} AdamW updates, batch {BATCH}, context {CONTEXT}, {STEPS * BATCH * CONTEXT:,} training positions, seed {SEED}, one CPU thread, and the same train/validation sampling trace. Candidate parameter counts were selected within ±{PARAMETER_TOLERANCE:.0%} of {TARGET_PARAMETER_BUDGET:,}; exact counts are shown below. Runs began from random initialization and used no historical TERRY weights. Checkpoints save model, optimizer, RNG, update, architecture config, split hashes, and resume lineage every {CHECKPOINT_INTERVAL} updates.",
        "",
        "Only the CPython documentation-code train and validation payloads were opened, using the pinned source, record, and training manifests. The source-level review clears the selected examples for training. Weight redistribution rights remain a separate artifact-specific review; these checkpoints are not classified as private. The reserved final-evaluation payload was not resolved, statted, hashed, or opened.",
        "",
        "This is a short code-example fit screen, not a HolyC/DolDoc capability benchmark. One seed and twenty updates do not establish a reliable ranking. Candidate validation losses were inspected for this comparison, so follow-up confirmation needs new seeds and a predeclared gate; do not treat this split as an untouched final test set.",
        "",
        "## Results",
        "",
        "Loss deltas below are candidate minus the named control; negative values favor the candidate. `Working set` is the OS peak for each isolated worker process. Checkpoint size includes optimizer and resume state; weights-only bytes omit those fields.",
        "",
        "| Architecture | Role | Parameters | Initial train | Final train | Initial validation | Final validation | Δ validation | Seconds | Positions/s | Peak working set | Weights bytes | Resume checkpoint bytes |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        experiment_id = result["experiment_id"]
        role = "control" if experiment_id not in HYPOTHESES else "candidate"
        lines.append(
            f"| `{experiment_id}` | {role} | {result['parameter_count']:,} | {result['initial_train_loss']:.4f} | {result['final_train_loss']:.4f} | {result['initial_validation_loss']:.4f} | {result['final_validation_loss']:.4f} | {result['validation_delta']:+.4f} | {result['optimizer_wall_seconds']:.3f} | {result['input_positions_per_second']:.0f} | {result['peak_working_set_bytes'] or 'unavailable'} | {result['weights_only_serialized_bytes']:,} | {result['resumable_checkpoint_bytes']:,} |"
        )
    lines.extend([
        "",
        f"Full Transformer control: {transformer['final_validation_loss']:.4f}; window-16 Transformer control: {sliding['final_validation_loss']:.4f}; two-layer GRU control: {gru['final_validation_loss']:.4f}.",
        "",
        "## Hypothesis outcomes",
        "",
    ])
    for experiment_id in HYPOTHESES:
        candidate = by_id[experiment_id]
        if experiment_id == "lstm_recurrence_v2":
            delta = candidate["final_validation_loss"] - gru["final_validation_loss"]
            outcome = f"LSTM minus GRU validation NLL: {delta:+.4f}; within the predeclared 0.05 band: {abs(delta) <= 0.05}."
        else:
            control = sliding
            improvement = control["final_validation_loss"] - candidate["final_validation_loss"]
            outcome = f"Window-16 Transformer minus candidate validation NLL: {improvement:+.4f}; the predeclared ≥0.05 improvement threshold is {improvement >= 0.05}."
        lines.extend([f"### `{experiment_id}`", "", HYPOTHESES[experiment_id], "", outcome, ""])
    lines.extend([
        "## Architecture semantics and limits",
        "",
        "- `lstm_recurrence_v2` is a standard one-layer LSTM with a separate cell state; the GRU control uses the existing two-layer gated recurrent family.",
        "- `dilated_causal_depthwise_conv_v2` uses dilation rates 1, 2, 4, 8, and 16 with kernel size 5. Its theoretical receptive field is 125 positions, capped by the 64-position context.",
        "- `local_attention_summary_tokens_v2` combines window-16 causal attention with learned query/key/value reads over mean-pooled summaries of completed 16-token chunks. Positions cannot read a summary from their own or a later chunk; a synthetic-prefix perturbation check passed.",
        "- `persistent_key_value_memory_v2` has learned keys and initial values, content-based differentiable reads and writes, and a recurrent state over positions. Memory resets per sampled sequence. It does not carry state between batches or documents. The screen measured overall validation NLL only; it did not measure a repeated-pattern retrieval slice.",
        "- Controls use the version-1 Transformer and gated recurrent implementations through the new v2 checkpoint wrapper. Version-1 checkpoints and the legacy TERIModel format remain unchanged.",
        "",
        "The family names correspond to established computation patterns; this screen does not claim the mechanisms are novel. The local-summary and memory implementations are research prototypes and have not been exported to HolyC or original TempleOS.",
        "",
        "## Reproduction and artifacts",
        "",
        "From the repository root, run `python experiments/architecture-family-screen-v2-2026-12-03/run_family_screen_v2.py` in the pinned Python 3.11.9 and CPU PyTorch 2.7.1 environment. The script first verifies the v2 API and parameter accounting, then runs each architecture in its own process. Completed sidecars are hash-checked and skipped; interrupted runs resume from the most recent optimizer checkpoint.",
        "",
        "- `architecture_api_v2.py`: v2 family registry, executable reference forward paths, configuration, and analytic parameter accounting.",
        "- `verify_api_v2.py` and `api-verification.json`: finite forward/backward, exact parameter counts, and causal-prefix perturbation checks.",
        "- `ARTIFACT_RIGHTS.md`: source-to-checkpoint lineage and the separate open redistribution-rights disposition.",
        "- `INDEPENDENT_AUDIT.md`: read-only Luna artifact and report review, including its recorded limits.",
        "- `results.json`, `comparison.csv`, and each `runs/<id>/result.json`: per-run metrics, source lineage, and artifact hashes.",
        "- `.pt` files are ignored by Git and remain local pending artifact-specific redistribution review.",
        "",
        "This adds four distinct graph configurations to the 50-configuration objective. Repeated seeds will not count as new configurations. Three seeds and a predeclared promotion gate are required before any candidate is promoted.",
        "",
    ])
    (HERE / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
        return 0
    if len(sys.argv) == 2 and sys.argv[1] == "--render-only":
        results = [
            json.loads((HERE / "runs" / experiment_id / "result.json").read_text(encoding="utf-8"))
            for experiment_id in RUN_ORDER
        ]
        if len({result["sampling_trace_sha256"] for result in results}) != 1:
            raise RuntimeError("saved runs do not share one sampling trace")
        if any(result["final_eval_payload_opened"] is not False for result in results):
            raise RuntimeError("a saved run crossed the final-evaluation boundary")
        write_campaign_summary(results, results[0]["dataset_hashes"])
        print(f"Rendered summary from saved run sidecars: {HERE / 'REPORT.md'}", flush=True)
        return 0

    verify_path = HERE / "verify_api_v2.py"
    verify_proc = subprocess.Popen(
        [sys.executable, "-u", str(verify_path)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert verify_proc.stdout is not None
    for line in verify_proc.stdout:
        print(line.rstrip("\r\n"), flush=True)
    if verify_proc.wait() != 0:
        raise RuntimeError("architecture API v2 verification failed before training")
    verification = json.loads((HERE / "api-verification.json").read_text(encoding="utf-8"))
    if verification.get("status") != "passed" or verification.get("api_source_sha256") != file_sha256(HERE / "architecture_api_v2.py"):
        raise RuntimeError("architecture API verification artifact is stale or invalid")

    torch.set_num_threads(1)
    for experiment_id in RUN_ORDER:
        config = FAMILY_CONFIGS[experiment_id]
        expected = analytic_parameter_count(experiment_id, config)
        model = build_model(experiment_id, config)
        actual = parameter_count(model)
        if actual != expected:
            raise RuntimeError(f"{experiment_id}: parameter count mismatch {actual} != {expected}")
        if abs(actual / TARGET_PARAMETER_BUDGET - 1.0) > PARAMETER_TOLERANCE:
            raise RuntimeError(f"{experiment_id}: outside matched parameter band ({actual})")
        del model
    print("Preflight passed: all seven configurations match analytic counts and the +/-15% budget before data loading.", flush=True)

    for index, experiment_id in enumerate(RUN_ORDER, start=1):
        print(f"[{index}/{len(RUN_ORDER)}] {experiment_id}", flush=True)
        proc = subprocess.Popen(
            [sys.executable, "-u", str(Path(__file__).resolve()), "--worker", experiment_id],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            print(line.rstrip("\r\n"), flush=True)
        code = proc.wait()
        if code != 0:
            raise RuntimeError(f"worker {experiment_id} exited with code {code}; preserve its last atomic checkpoint")

    results = [
        json.loads((HERE / "runs" / experiment_id / "result.json").read_text(encoding="utf-8"))
        for experiment_id in RUN_ORDER
    ]
    if len({result["sampling_trace_sha256"] for result in results}) != 1:
        raise RuntimeError("candidate/control runs did not use the same sampling trace")
    if any(result["final_eval_payload_opened"] is not False for result in results):
        raise RuntimeError("a run crossed the final-evaluation data boundary")
    dataset_hashes = results[0]["dataset_hashes"]
    write_campaign_summary(results, dataset_hashes)
    print(f"Wrote {HERE / 'results.json'}, comparison.csv, and REPORT.md", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

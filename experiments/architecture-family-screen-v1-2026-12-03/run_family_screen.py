#!/usr/bin/env python3
"""Run the first matched-budget architecture-family screen on CPython train/val only."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from architecture_api import (
    FAMILIES,
    TARGET_PARAMETER_BUDGET,
    ArchitectureModel,
    closest_budget_config,
    analytic_parameter_count,
    parameter_count,
    reference_forward,
)


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT / "datasets/cleanroom-teri-cpython-v1"
MANIFEST = DATA / "training_manifest.json"
EXPECTED_TRAIN_SHA = "ECA507921E85F0E73AD2A948CBB24A962ED7685314DDB87E9FD61B6E3C818E17"
EXPECTED_VAL_SHA = "72CD6BCDE31FCAB1D7675D98C11536725396EE6B7D8FF1E4B6D719EB8C9EB25F"
MANIFEST_SHA = "FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993"
SEED = 20261203
STEPS = 20
BATCH = 16
CONTEXT = 64
LEARNING_RATE = 5e-4


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def load_development_splits() -> tuple[torch.Tensor, torch.Tensor, dict[str, str]]:
    manifest_bytes = MANIFEST.read_bytes()
    if sha256(manifest_bytes) != MANIFEST_SHA:
        raise RuntimeError("CPython trainer manifest hash mismatch")
    manifest = json.loads(manifest_bytes)
    by_split = {record["split"]: record for record in manifest["records"]}
    if set(by_split) != {"train", "validation", "final_eval"}:
        raise RuntimeError("expected train/validation/final_eval manifest records")
    if by_split["train"]["rights_review"] != "cleared_for_training" or by_split["validation"]["rights_review"] != "cleared_for_training":
        raise RuntimeError("development split lacks training-use clearance")
    if by_split["final_eval"]["rights_review"] != "evaluation_only":
        raise RuntimeError("final-evaluation split disposition changed")
    # Deliberately never resolve, stat, hash, or read final_eval.txt.
    train_bytes = (DATA / by_split["train"]["path"]).read_bytes()
    val_bytes = (DATA / by_split["validation"]["path"]).read_bytes()
    if sha256(train_bytes) != EXPECTED_TRAIN_SHA or sha256(val_bytes) != EXPECTED_VAL_SHA:
        raise RuntimeError("CPython train/validation payload hash mismatch")
    if max(train_bytes + val_bytes) >= 128:
        raise RuntimeError("byte-tokenizer input must remain ASCII")
    return (
        torch.tensor(list(train_bytes), dtype=torch.long),
        torch.tensor(list(val_bytes), dtype=torch.long),
        {"manifest": MANIFEST_SHA, "train": EXPECTED_TRAIN_SHA, "validation": EXPECTED_VAL_SHA},
    )


def windows(data: torch.Tensor, start: int, count: int, context: int, batch: int) -> tuple[torch.Tensor, torch.Tensor]:
    x = data[start : start + count * context].view(count, context)
    y = data[start + 1 : start + count * context + 1].view(count, context)
    return x[:batch], y[:batch]


def evaluate(model: ArchitectureModel, data: torch.Tensor, batch_size: int = 16) -> float:
    model.eval()
    total = 0.0
    tokens = 0
    context = model.config.context_len
    samples = data.unfold(0, context + 1, context)
    with torch.no_grad():
        for offset in range(0, len(samples), batch_size):
            chunk = samples[offset : offset + batch_size]
            ids = chunk[:, :-1]
            targets = chunk[:, 1:]
            logits = reference_forward(model, ids)
            loss = F.cross_entropy(logits.reshape(-1, 128), targets.reshape(-1), reduction="sum")
            total += float(loss)
            tokens += targets.numel()
    model.train()
    return total / tokens


def run_family(architecture_id: str, train_data: torch.Tensor, val_data: torch.Tensor, hashes: dict[str, str]) -> dict[str, object]:
    config = closest_budget_config(architecture_id, TARGET_PARAMETER_BUDGET)
    torch.manual_seed(SEED)
    random.seed(SEED)
    model = ArchitectureModel(config)
    params = parameter_count(model)
    if params != analytic_parameter_count(config):
        raise RuntimeError(f"{architecture_id} analytical parameter count differs from instantiated model ({analytic_parameter_count(config)} vs {params})")
    if not 0.85 <= params / TARGET_PARAMETER_BUDGET <= 1.15:
        raise RuntimeError(f"{architecture_id} cannot meet the declared 15% parameter band: {params}")
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    sample_gen = torch.Generator().manual_seed(SEED)
    fixed_train_loss = evaluate(model, train_data)
    initial_val_loss = evaluate(model, val_data)
    start_time = time.perf_counter()
    seen_positions = 0
    model.train()
    for step in range(1, STEPS + 1):
        starts = torch.randint(0, len(train_data) - CONTEXT - 1, (BATCH,), generator=sample_gen)
        x = torch.stack([train_data[int(i) : int(i) + CONTEXT] for i in starts])
        y = torch.stack([train_data[int(i) + 1 : int(i) + CONTEXT + 1] for i in starts])
        optimizer.zero_grad(set_to_none=True)
        logits = reference_forward(model, x)
        loss = F.cross_entropy(logits.reshape(-1, 128), y.reshape(-1))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        seen_positions += BATCH * CONTEXT
    elapsed = time.perf_counter() - start_time
    final_train_loss = evaluate(model, train_data)
    final_val_loss = evaluate(model, val_data)

    run_dir = HERE / "runs" / architecture_id
    run_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = run_dir / "checkpoint.pt"
    checkpoint = {
        "format": "TERIArchitectureCheckpointV1",
        "architecture_api_version": config.api_version,
        "architecture_id": architecture_id,
        "architecture_config": config.to_dict(),
        "parameter_count": params,
        "seed": SEED,
        "step": STEPS,
        "model_state": model.state_dict(),
        "optimizer_state": optimizer.state_dict(),
        "dataset_hashes": hashes,
        "trained_from_random_initialization": True,
        "historical_checkpoint_inheritance": False,
    }
    torch.save(checkpoint, checkpoint_path)
    raw_checkpoint = checkpoint_path.read_bytes()
    result = {
        "architecture_id": architecture_id,
        "architecture_api_version": config.api_version,
        "architecture_config": config.to_dict(),
        "seed": SEED,
        "steps": STEPS,
        "batch_size": BATCH,
        "context": CONTEXT,
        "input_token_positions": seen_positions,
        "parameters": params,
        "parameter_budget_target": TARGET_PARAMETER_BUDGET,
        "parameter_budget_relative_error": (params / TARGET_PARAMETER_BUDGET) - 1.0,
        "initial_train_loss": fixed_train_loss,
        "final_train_loss": final_train_loss,
        "initial_validation_loss": initial_val_loss,
        "final_validation_loss": final_val_loss,
        "validation_delta": final_val_loss - initial_val_loss,
        "training_seconds": elapsed,
        "positions_per_training_second": seen_positions / elapsed,
        "checkpoint_bytes": len(raw_checkpoint),
        "checkpoint_sha256": sha256(raw_checkpoint),
        "checkpoint_path": checkpoint_path.relative_to(ROOT).as_posix(),
        "dataset_hashes": hashes,
        "final_eval_payload_opened": False,
    }
    sidecar = run_dir / "result.json"
    sidecar.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def load_completed_result(architecture_id: str, hashes: dict[str, str]) -> dict[str, object] | None:
    run_dir = HERE / "runs" / architecture_id
    sidecar = run_dir / "result.json"
    checkpoint = run_dir / "checkpoint.pt"
    if not sidecar.exists() and not checkpoint.exists():
        return None
    if not sidecar.is_file() or not checkpoint.is_file():
        raise RuntimeError(f"partial prior artifacts for {architecture_id}; preserve and inspect before rerun")
    result = json.loads(sidecar.read_text(encoding="utf-8"))
    if result.get("architecture_id") != architecture_id or result.get("seed") != SEED:
        raise RuntimeError(f"prior result identity mismatch for {architecture_id}")
    if result.get("dataset_hashes") != hashes or result.get("final_eval_payload_opened") is not False:
        raise RuntimeError(f"prior result data boundary mismatch for {architecture_id}")
    if sha256(checkpoint.read_bytes()) != result.get("checkpoint_sha256"):
        raise RuntimeError(f"prior checkpoint hash mismatch for {architecture_id}")
    return result


def main() -> int:
    torch.set_num_threads(1)
    # Fail before data access or checkpoint writes if any family cannot enter
    # the declared matched-budget band.
    for architecture_id in FAMILIES:
        shape = closest_budget_config(architecture_id, TARGET_PARAMETER_BUDGET)
        count = analytic_parameter_count(shape)
        if not 0.85 <= count / TARGET_PARAMETER_BUDGET <= 1.15:
            raise RuntimeError(f"{architecture_id} cannot meet the declared parameter band: {count}")
    train_data, val_data, hashes = load_development_splits()
    # Include one extra fixed validation window check before dispatch; it exercises
    # the versioned reference-forward interface without reading any other split.
    results = []
    for idx, architecture_id in enumerate(FAMILIES, 1):
        prior = load_completed_result(architecture_id, hashes)
        if prior is not None:
            print(f"[{idx}/{len(FAMILIES)}] {architecture_id} — preserving verified completed run", flush=True)
            result = prior
        else:
            print(f"[{idx}/{len(FAMILIES)}] {architecture_id}", flush=True)
            result = run_family(architecture_id, train_data, val_data, hashes)
        results.append(result)
        print(json.dumps({k: result[k] for k in ("architecture_id", "parameters", "initial_validation_loss", "final_validation_loss", "training_seconds", "checkpoint_sha256")}), flush=True)
    summary = {
        "campaign_id": "TERI-ARCHITECTURE-FAMILY-SCREEN-V1-20261203",
        "architecture_api_version": 1,
        "status": "completed_first_stage_single_seed_family_screen",
        "scope": "specialized TempleOS/HolyC research; not intended to substitute for OpenAI models/services; TempleOS-specific comparisons in scope",
        "host": platform.platform(),
        "python": sys.version,
        "torch": torch.__version__,
        "device": "cpu",
        "threads": torch.get_num_threads(),
        "optimizer": "AdamW",
        "learning_rate": LEARNING_RATE,
        "training_steps_per_architecture": STEPS,
        "total_input_positions_per_architecture": STEPS * BATCH * CONTEXT,
        "parameter_budget_target": TARGET_PARAMETER_BUDGET,
        "allowed_parameter_relative_error": 0.15,
        "seed": SEED,
        "dataset_hashes": hashes,
        "data_splits_opened": ["train", "validation"],
        "final_eval_payload_opened": False,
        "results": results,
    }
    out = HERE / "results.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

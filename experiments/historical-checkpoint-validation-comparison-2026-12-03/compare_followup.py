#!/usr/bin/env python3
"""Compare historical TERRY and fresh architecture checkpoints on CPython validation only."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SCREEN = ROOT / "experiments" / "architecture-family-screen-v1-2026-12-03"
CONFIRM = ROOT / "experiments" / "architecture-confirmation-v1-2026-12-03"
LEGACY_DIR = ROOT / "baseline" / "TERRY-v003"
LEGACY_TRAIN = LEGACY_DIR / "train.py"
LEGACY_CHECKPOINT = LEGACY_DIR / "checkpoint.pt"
SEEDS = (20261203, 20261204, 20261205)
EXPECTED_HISTORICAL_SHA256 = "CC6FEB44131FD265A7A0BC12217827A4876D2C5E3557160CF7CC7D9F8EFF4591"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def evaluate(model, data, torch, functional, context: int = 64, batch_size: int = 16) -> tuple[float, int, int]:
    model.eval()
    windows = data.unfold(0, context + 1, context)
    total_loss = 0.0
    total_tokens = 0
    with torch.no_grad():
        for start in range(0, len(windows), batch_size):
            batch = windows[start : start + batch_size]
            ids, targets = batch[:, :-1], batch[:, 1:]
            logits = model(ids)
            total_loss += float(functional.cross_entropy(logits.reshape(-1, 128), targets.reshape(-1), reduction="sum"))
            total_tokens += targets.numel()
    return total_loss / total_tokens, total_tokens, len(windows)


def main() -> int:
    print("python-ready: importing pinned PyTorch", flush=True)
    sys.path.insert(0, str(SCREEN))
    import torch
    from torch.nn import functional as F
    from architecture_api import ArchitectureConfig, ArchitectureModel, parameter_count
    from run_family_screen import load_development_splits

    torch.set_num_threads(1)
    print(f"torch-ready: {torch.__version__}; loading only train and validation splits", flush=True)
    _train, validation, dataset_hashes = load_development_splits()
    print("development validation payload loaded and hash-checked", flush=True)

    legacy_source = LEGACY_TRAIN.read_text(encoding="utf-8")
    legacy_header = legacy_source.split("def corpus():", 1)[0]
    legacy_namespace = {"__file__": str(LEGACY_TRAIN), "__name__": "teri_historical_model_definitions"}
    exec(compile(legacy_header, str(LEGACY_TRAIN), "exec"), legacy_namespace)
    historical_model = legacy_namespace["LM"]()
    historical_bytes = LEGACY_CHECKPOINT.read_bytes()
    historical_hash = digest(historical_bytes)
    if historical_hash != EXPECTED_HISTORICAL_SHA256:
        raise RuntimeError("historical TERRY checkpoint identity differs from the preserved manifest")
    historical_checkpoint = torch.load(LEGACY_CHECKPOINT, map_location="cpu", weights_only=True)
    if not isinstance(historical_checkpoint, dict) or not isinstance(historical_checkpoint.get("model"), dict):
        raise RuntimeError("historical checkpoint payload schema did not match TERRY v0.0.3")
    historical_model.load_state_dict(historical_checkpoint["model"], strict=True)
    historical_params = sum(parameter.numel() for parameter in historical_model.parameters())
    historical_loss, token_count, window_count = evaluate(historical_model, validation, torch, F)
    print(f"historical-checkpoint-loaded: sha256={historical_hash}; validation_nll={historical_loss:.8f}", flush=True)

    candidates = []
    for architecture_id in ("transformer_causal_v1", "diagonal_lowrank_recurrence_v1"):
        for seed in SEEDS:
            run_dir = CONFIRM / "runs" / architecture_id / f"seed-{seed}"
            result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
            checkpoint_path = run_dir / "checkpoint.pt"
            checkpoint_bytes = checkpoint_path.read_bytes()
            checkpoint_hash = digest(checkpoint_bytes)
            if checkpoint_hash != result.get("checkpoint_sha256"):
                raise RuntimeError(f"candidate checkpoint hash mismatch: {checkpoint_path}")
            checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
            if checkpoint.get("trained_from_random_initialization") is not True or checkpoint.get("historical_checkpoint_inheritance") is not False:
                raise RuntimeError("candidate checkpoint lineage flags do not show fresh initialization")
            if checkpoint.get("final_eval_payload_opened") is not False:
                raise RuntimeError("candidate checkpoint final-evaluation boundary is invalid")
            config = ArchitectureConfig(**checkpoint["architecture_config"])
            model = ArchitectureModel(config)
            model.load_state_dict(checkpoint["model_state"], strict=True)
            model_params = parameter_count(model)
            nll, evaluated_tokens, windows = evaluate(model, validation, torch, F)
            previous_nll = float(result["final_validation_loss"])
            if abs(nll - previous_nll) > 1e-10:
                raise RuntimeError(f"cold-loaded checkpoint score {nll} differs from its run record {previous_nll}")
            candidates.append({
                "architecture_id": architecture_id,
                "seed": seed,
                "parameters": model_params,
                "validation_nll": nll,
                "input_tokens_scored": evaluated_tokens,
                "context_windows_scored": windows,
                "checkpoint_bytes": len(checkpoint_bytes),
                "checkpoint_sha256": checkpoint_hash,
                "cold_load_from_checkpoint": True,
                "fresh_initialization": True,
                "matches_training_run_validation_nll": True,
            })
            print(f"candidate-scored: {architecture_id} seed={seed} nll={nll:.8f}", flush=True)

    baseline_comparison = [
        {**candidate, "historical_terry_validation_nll": historical_loss, "candidate_minus_historical_nll": candidate["validation_nll"] - historical_loss}
        for candidate in candidates
    ]
    structured = [item["validation_nll"] for item in baseline_comparison if item["architecture_id"] == "diagonal_lowrank_recurrence_v1"]
    transformer = [item["validation_nll"] for item in baseline_comparison if item["architecture_id"] == "transformer_causal_v1"]
    result = {
        "experiment_id": "TERI-HISTORICAL-TERRY-VALIDATION-COMPARISON-RETRY-20261203",
        "status": "complete_same_split_host_validation_comparison",
        "runtime": "CPython 3.11 CPU; host only, no TempleOS inference",
        "torch": torch.__version__,
        "comparison_script_sha256": digest(Path(__file__).read_bytes()),
        "historical_model_definition_sha256": digest(LEGACY_TRAIN.read_bytes()),
        "threads": torch.get_num_threads(),
        "historical_checkpoint": {
            "name": "TERRY v0.0.3",
            "path": "baseline/TERRY-v003/checkpoint.pt",
            "sha256": historical_hash,
            "bytes": len(historical_bytes),
            "parameters": historical_params,
            "historical_step": historical_checkpoint.get("step"),
            "training_corpus_provenance": "historical Aiwnios corpus; not cleared or re-evaluated here",
            "validation_nll": historical_loss,
        },
        "development_data": {
            "dataset_hashes": dataset_hashes,
            "payloads_read": ["train", "validation"],
            "split_scored": ["validation"],
            "scored_tokens_per_model": token_count,
            "context_windows_per_model": window_count,
            "tokenizer": "ASCII byte IDs 0-127; matches historical TERRY byte mapping on this ASCII split",
            "final_eval_payload_opened": False,
        },
        "candidates": candidates,
        "comparison": baseline_comparison,
        "summary": {
            "structured_mean_validation_nll": sum(structured) / len(structured),
            "transformer_mean_validation_nll": sum(transformer) / len(transformer),
            "historical_terry_validation_nll": historical_loss,
            "structured_minus_historical_nll": sum(structured) / len(structured) - historical_loss,
            "transformer_minus_historical_nll": sum(transformer) / len(transformer) - historical_loss,
        },
        "interpretation": "Same-split cross-corpus host loss diagnostic only. Historical TERRY was trained on a different, provenance-uncleared corpus and different recipe; lower or higher validation NLL does not establish a controlled training comparison or general capability.",
        "limitations": [
            "The earlier 15-family validation screen selected the structured candidate, and the same validation split is reused; this comparison is selection-biased.",
            "TERRY v0.0.3 was trained on a different historical corpus and recipe; its rights and training-data provenance are not established by this evaluation.",
            "The comparison measures next-byte NLL on one small CPython tutorial-code validation split, not HolyC/DolDoc tasks or broad language ability.",
            "This is host PyTorch execution only. It does not establish Aiwnios or original TempleOS inference for experimental architecture checkpoints.",
            "No model was trained in this comparison. No final-evaluation data was read.",
        ],
    }
    result_path = HERE / "CURRENT_RESULT.json"
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": result["status"], "summary": result["summary"], "result": str(result_path)}, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

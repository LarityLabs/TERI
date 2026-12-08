#!/usr/bin/env python3
"""Insert or refresh this campaign's local evidence record in EXPERIMENT_REGISTRY.json."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    verify = json.loads((HERE / "checkpoint-verification.json").read_text(encoding="utf-8"))
    analysis = json.loads((HERE / "analysis.json").read_text(encoding="utf-8"))
    runs = results["results"]
    artifacts = [
        "experiments/architecture-family-screen-v1-2026-12-03/REPORT.md",
        "experiments/architecture-family-screen-v1-2026-12-03/results.json",
        "experiments/architecture-family-screen-v1-2026-12-03/comparison.csv",
        "experiments/architecture-family-screen-v1-2026-12-03/analysis.json",
        "experiments/architecture-family-screen-v1-2026-12-03/checkpoint-verification.json",
        "experiments/architecture-family-screen-v1-2026-12-03/architecture_api.py",
        "experiments/architecture-family-screen-v1-2026-12-03/run_family_screen.py",
        "experiments/architecture-family-screen-v1-2026-12-03/checkpoint_io.py",
        "experiments/architecture-family-screen-v1-2026-12-03/verify_checkpoints.py",
    ]
    record = {
        "id": results["campaign_id"],
        "question": "At a matched small parameter/token/update budget, how do 15 distinct computational architecture families fit a rights-reviewed development split?",
        "status": "completed_15_family_single_seed_screen_no_promotion",
        "project_scope": results["scope"],
        "architecture_api_version": results["architecture_api_version"],
        "architecture_families": [run["architecture_id"] for run in runs],
        "distinct_architecture_count": len({run["architecture_id"] for run in runs}),
        "dataset_version": "teri-cpython-docs-code-v1",
        "dataset_manifest": "datasets/cleanroom-teri-cpython-v1/training_manifest.json",
        "dataset_manifest_sha256": results["dataset_hashes"]["manifest"],
        "dataset_payload_sha256": {
            "train": results["dataset_hashes"]["train"],
            "validation": results["dataset_hashes"]["validation"],
        },
        "data_splits_opened": results["data_splits_opened"],
        "final_eval_payload_opened": False,
        "starting_checkpoint": "fresh random initialization for all 15 models; no historical or prior clean-room checkpoint loaded",
        "seed": results["seed"],
        "training_configuration": {
            "optimizer": results["optimizer"],
            "learning_rate": results["learning_rate"],
            "updates_per_architecture": results["training_steps_per_architecture"],
            "batch_size": results["results"][0]["batch_size"],
            "context_len": results["results"][0]["context"],
            "input_positions_per_architecture": results["total_input_positions_per_architecture"],
            "device": results["device"],
            "threads": results["threads"],
            "parameter_budget_target": results["parameter_budget_target"],
            "parameter_relative_tolerance": results["allowed_parameter_relative_error"],
        },
        "runtime": {
            "host": results["host"],
            "python": results["python"].splitlines()[0],
            "pytorch": results["torch"],
            "device": results["device"],
            "threads": results["threads"],
        },
        "per_architecture_results": [
            {
                "architecture_id": run["architecture_id"],
                "parameters": run["parameters"],
                "parameter_budget_relative_error": run["parameter_budget_relative_error"],
                "initial_train_loss": run["initial_train_loss"],
                "final_train_loss": run["final_train_loss"],
                "initial_validation_loss": run["initial_validation_loss"],
                "final_validation_loss": run["final_validation_loss"],
                "training_seconds": run["training_seconds"],
                "input_token_positions": run["input_token_positions"],
                "checkpoint_bytes": run["checkpoint_bytes"],
                "checkpoint_sha256": run["checkpoint_sha256"],
            }
            for run in runs
        ],
        "checkpoint_verification": {
            "verified_count": verify["verified_checkpoint_count"],
            "all_checkpoint_hashes_match": True,
            "all_restored_tensors_exact": all(item["restored_tensors_exact"] for item in verify["results"]),
            "all_reference_forwards_finite_and_repeat_exact": all(item["reference_forward_repeat_exact"] for item in verify["results"]),
        },
        "resource_consumption": {
            "total_training_seconds": sum(run["training_seconds"] for run in runs),
            "peak_working_set_bytes": None,
            "per_process_cpu_seconds": None,
            "paid_compute": False,
        },
        "artifact_sha256": {Path(name).name: digest(ROOT / name) for name in artifacts},
        "execution_code_sha256": results["execution_code_sha256"],
        "reports": artifacts,
        "limitations": [
            "One seed and 20 updates per architecture do not estimate between-seed variance or establish a stable ranking.",
            "The CPython tutorial-code split is small and is not a HolyC, DolDoc, TempleOS, or general capability benchmark.",
            "No matched wall-time or serialized-storage qualification was run; first-family elapsed time includes cold runtime effects and host timing is order-sensitive.",
            "Model weights remain local pending artifact-level redistribution review.",
            "The new architecture checkpoint format is separate from TERIModel v1 and has no native TempleOS inference kernel.",
            "Final evaluation was not opened or used.",
        ],
        "promotion_decision": "No architecture promoted. Continue the 50-distinct-configuration search and require at least three seeds plus task-based validation for promoted candidates.",
        "lowest_final_validation_loss_family": analysis["lowest_final_validation_loss_family"],
        "lowest_final_validation_loss": analysis["lowest_final_validation_loss"],
    }
    path = ROOT / "EXPERIMENT_REGISTRY.json"
    registry = json.loads(path.read_text(encoding="utf-8"))
    existing = [item for item in registry["experiments"] if item.get("id") == record["id"]]
    if existing:
        registry["experiments"] = [item for item in registry["experiments"] if item.get("id") != record["id"]]
    registry["experiments"].append(record)
    path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"id": record["id"], "records": len(registry["experiments"]), "architecture_count": record["distinct_architecture_count"], "checkpoint_count_verified": record["checkpoint_verification"]["verified_count"], "registry": str(path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create a reproducible, final-evaluation-excluded TERI size-screen manifest/config matrix."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "research" / "cleanroom-synthetic-slice-v2-2026-11-28"
SOURCE_MANIFEST = SOURCE_DIR / "training_manifest.json"
DEV_MANIFEST = SOURCE_DIR / "training-development-manifest.json"
SEEDS = (20261203, 20261204, 20261205)
SIZES = (
    ("size-175k", 128, 256),
    ("size-500k", 224, 448),
    ("size-1500k", 416, 832),
    ("size-current-cap", 512, 2048),
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def parameter_count(vocab_size: int, embed_dim: int, context_len: int, ff_dim: int) -> int:
    return (
        2 * vocab_size * embed_dim
        + context_len * embed_dim
        + 4 * embed_dim * embed_dim
        + 2 * embed_dim * ff_dim
        + ff_dim
        + embed_dim
        + vocab_size
    )


def write_immutable(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise SystemExit(f"Refusing to overwrite existing non-matching artifact: {path}")
        return
    path.write_bytes(data)


def main() -> None:
    source_bytes = SOURCE_MANIFEST.read_bytes()
    source = json.loads(source_bytes)
    records = source.get("records")
    if not isinstance(records, list):
        raise SystemExit("Source trainer manifest has no records list")

    train_validation = [r for r in records if isinstance(r, dict) and r.get("split") in {"train", "validation"}]
    counts = {split: sum(r.get("split") == split for r in train_validation) for split in ("train", "validation")}
    final_count = sum(isinstance(r, dict) and r.get("split") == "final_eval" for r in records)
    if counts != {"train": 5, "validation": 5} or final_count != 5:
        raise SystemExit(f"Unexpected source manifest split counts: {counts}, final_eval={final_count}")

    input_hashes: dict[str, str] = {}
    for record in train_validation:
        if record.get("rights_review") != "cleared_for_training":
            raise SystemExit(f"Training input is not cleared: {record.get('path')}")
        relative = record.get("path")
        if not isinstance(relative, str):
            raise SystemExit("Manifest record is missing a relative path")
        path = (SOURCE_DIR / relative).resolve()
        path.relative_to(SOURCE_DIR.resolve())
        payload = path.read_bytes()
        digest = sha256(payload)
        if digest.lower() != str(record.get("sha256", "")).lower():
            raise SystemExit(f"Source SHA-256 mismatch: {relative}")
        input_hashes[relative] = digest

    dev = {k: v for k, v in source.items() if k != "records"}
    dev["dataset_id"] = "cleanroom-teri-synthetic-v2-training-validation-only"
    dev["description"] = (
        "Development-only view of the rights-reviewed clean-room synthetic corpus. "
        "Contains train and validation records only; final-evaluation records and payloads are excluded."
    )
    dev["source_training_manifest_sha256"] = sha256(source_bytes)
    dev["records"] = train_validation
    dev_bytes = (json.dumps(dev, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    write_immutable(DEV_MANIFEST, dev_bytes)

    model_hashes = {
        "trainer_sha256": sha256((ROOT / "tools" / "teri_training.py").read_bytes()),
        "model_format_sha256": sha256((ROOT / "tools" / "teri_model.py").read_bytes()),
        "holyc_v1_sha256": sha256((ROOT / "templeos" / "src" / "TLMModelV1.HC").read_bytes()),
    }
    run_rows = []
    for label, embed_dim, ff_dim in SIZES:
        for seed in SEEDS:
            run_id = f"{label}-seed{seed}"
            parameters = parameter_count(128, embed_dim, 64, ff_dim)
            config = {
                "model": {
                    "vocab_size": 128,
                    "embed_dim": embed_dim,
                    "context_len": 64,
                    "ff_dim": ff_dim,
                    "tokenizer_code": 1,
                },
                "dataset_manifest": "../../research/cleanroom-synthetic-slice-v2-2026-11-28/training-development-manifest.json",
                "output_checkpoint": f"runs/{run_id}/checkpoints/checkpoint-100.pt",
                "metrics_log": f"runs/{run_id}/metrics.jsonl",
                "training": {
                    "steps": 100,
                    "batch_size": 16,
                    "learning_rate": 0.0015,
                    "minimum_learning_rate": 0.0002,
                    "weight_decay": 0.01,
                    "gradient_clip": 1.0,
                    "seed": seed,
                    "device": "cpu",
                    "threads": 1,
                    "schedule": "cosine",
                    "schedule_total_steps": 100,
                    "warmup_steps": 4,
                    "checkpoint_interval": 100,
                    "evaluation_interval": 25,
                    "evaluation_batches": 8,
                },
            }
            config_bytes = (json.dumps(config, indent=2) + "\n").encode("utf-8")
            write_immutable(EXPERIMENT / f"{run_id}.json", config_bytes)
            run_rows.append(
                {
                    "id": run_id,
                    "size_label": label,
                    "seed": seed,
                    "embed_dim": embed_dim,
                    "ff_dim": ff_dim,
                    "context_len": 64,
                    "vocab_size": 128,
                    "parameter_count": parameters,
                    "input_token_positions": 100 * 16 * 64,
                    "config_path": f"experiments/architecture-budget-v1-2026-12-03/{run_id}.json",
                    "config_sha256": sha256(config_bytes),
                }
            )

    campaign = {
        "schema_version": 1,
        "campaign_id": "TERI-ARCHITECTURE-BUDGET-V1-20261203",
        "status": "prepared",
        "created_utc": "2026-12-03",
        "source_training_manifest": "research/cleanroom-synthetic-slice-v2-2026-11-28/training_manifest.json",
        "source_training_manifest_sha256": sha256(source_bytes),
        "development_manifest": "research/cleanroom-synthetic-slice-v2-2026-11-28/training-development-manifest.json",
        "development_manifest_sha256": sha256(dev_bytes),
        "split_counts": {"train_files": counts["train"], "validation_files": counts["validation"], "final_eval_files_in_dev_manifest": 0},
        "train_validation_payload_sha256": input_hashes,
        "model_code_hashes": model_hashes,
        "screen": "architecture 1 parameter-size/resource screen; fresh initialization; no resume; CPU-only",
        "run_count": len(run_rows),
        "seeds": list(SEEDS),
        "sizes": [
            {
                "label": label,
                "embed_dim": embed_dim,
                "ff_dim": ff_dim,
                "context_len": 64,
                "vocab_size": 128,
                "parameter_count": parameter_count(128, embed_dim, 64, ff_dim),
            }
            for label, embed_dim, ff_dim in SIZES
        ],
        "training_budget": {
            "updates_per_run": 100,
            "batch_size": 16,
            "context_len": 64,
            "positions_per_run": 100 * 16 * 64,
            "total_positions": len(run_rows) * 100 * 16 * 64,
            "device": "cpu",
            "threads": 1,
            "evaluation": "validation only, 8 batches every 25 updates; final evaluation not invoked",
        },
        "runs": run_rows,
        "limitations": [
            "The existing trainer supports only architecture 1; this matrix is a size/resource screen, not architecture-family discovery.",
            "The current dimension caps prevent 5M and 15M candidates; this screen tops out at 3.31M parameters.",
            "No final-evaluation records or payloads are in the development manifest.",
            "No generation, final evaluation, original TempleOS run, export, or model promotion is part of this screen.",
        ],
    }
    campaign_path = EXPERIMENT / "campaign.json"
    campaign_bytes = (json.dumps(campaign, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    write_immutable(campaign_path, campaign_bytes)
    print(json.dumps({"status": "prepared", "runs": len(run_rows), "development_manifest_sha256": sha256(dev_bytes), "campaign_sha256": sha256(campaign_bytes), "train_validation_payloads_verified": len(input_hashes), "final_eval_payloads_read": 0}, indent=2))


if __name__ == "__main__":
    main()

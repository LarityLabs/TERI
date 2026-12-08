#!/usr/bin/env python3
"""Compare TERI checkpoints on the CPython-only held-out file-family split."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.compare_cleanroom_to_historical import final_files, load_checkpoint, score, sha256


def score_model(label: str, role: str, checkpoint_path: Path, records: list[dict[str, Any]]) -> dict[str, Any]:
    checkpoint_path = checkpoint_path.resolve()
    checkpoint, model, dimensions = load_checkpoint(checkpoint_path)
    return {
        "label": label,
        "role": role,
        "checkpoint_sha256": sha256(checkpoint_path.read_bytes()),
        "checkpoint_step": int(checkpoint.get("step", 0)),
        "training_manifest_sha256": checkpoint.get("dataset_manifest_sha256"),
        "dimensions": dimensions,
        "score": score(model, dimensions, records),
    }


def compare(manifest_path: Path, fresh_path: Path, v2_path: Path, terry_path: Path) -> dict[str, Any]:
    manifest, records, manifest_sha = final_files(manifest_path)
    fresh_checkpoint, fresh_model, fresh_dimensions = load_checkpoint(fresh_path)
    if fresh_checkpoint.get("dataset_manifest_sha256", "").upper() != manifest_sha:
        raise ValueError("fresh checkpoint was not trained against the CPython tranche training manifest")
    if fresh_checkpoint.get("training_configuration", {}).get("resume_checkpoint"):
        raise ValueError("fresh CPython checkpoint declares a resume source")
    if int(fresh_checkpoint.get("starting_step", 0)) != 0:
        raise ValueError("fresh CPython checkpoint did not start at step zero")
    if int(fresh_checkpoint.get("step", 0)) <= 0:
        raise ValueError("fresh CPython checkpoint has no training steps")

    models = [
        {
            "label": "TERI clean-room CPython source experiment",
            "role": "fresh random-init training on the reviewed CPython train split",
            "checkpoint_sha256": sha256(fresh_path.read_bytes()),
            "checkpoint_step": int(fresh_checkpoint["step"]),
            "training_manifest_sha256": fresh_checkpoint["dataset_manifest_sha256"],
            "dimensions": fresh_dimensions,
            "score": score(fresh_model, fresh_dimensions, records),
        },
        score_model(
            "TERI clean-room v2",
            "cross-domain reference trained on the earlier synthetic v2 corpus; not a TERRY checkpoint",
            v2_path,
            records,
        ),
        score_model(
            "Historical TERRY v0.0.3",
            "local comparison-only checkpoint with unresolved corpus provenance; not used for training or publication",
            terry_path,
            records,
        ),
    ]
    if any(row["dimensions"] != fresh_dimensions for row in models[1:]):
        raise ValueError("checkpoints have different dimensions; refusing like-for-like comparison")

    return {
        "schema_version": 1,
        "status": "scored",
        "dataset": {
            "dataset_id": manifest.get("dataset_id"),
            "training_manifest_sha256": manifest_sha,
            "evaluation_scope": "final_eval.txt only; the evaluator opens no train or validation payload bytes",
            "record_count": len(records),
            "records": [{"path": row["path"], "sha256": row["sha256"], "bytes": len(row["bytes"])} for row in records],
        },
        "evaluation": {
            "context_len": fresh_dimensions["context_len"],
            "tokenizer": "ASCII-128; bytes >= 128 are replaced by '?' (63)",
            "models": models,
        },
        "limitations": [
            "The 22 held-out snippets contain only 390 bytes and this evaluation scores 326 next-byte positions; results are narrow and noisy.",
            "This is byte-level prediction on Python tutorial code from a held-out documentation-file family, not execution or semantic code-correctness evidence.",
            "The fresh model's validation loss and final score do not establish general language or TempleOS/HolyC capability.",
            "Historical TERRY appears only as a local comparison checkpoint; its corpus provenance remains unresolved.",
            "The CPython source review clears the selected code records for training, not model weights or checkpoints; artifact licensing remains a separate review.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--fresh-checkpoint", type=Path, required=True)
    parser.add_argument("--v2-checkpoint", type=Path, required=True)
    parser.add_argument("--historical-terry-checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare(args.manifest, args.fresh_checkpoint, args.v2_checkpoint, args.historical_terry_checkpoint)
    rendered = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite {args.output}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

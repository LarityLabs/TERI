from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r".")
EXP = ROOT / "experiments/cleanroom-v2-holydoc-continuation-readiness-2026-11-29"
SOURCE = ROOT / "research/cleanroom-synthetic-holyc-dolldoc-2026-11-29/v2"
DATA = EXP / "data"
DATA.mkdir(parents=True, exist_ok=True)

rows: list[dict[str, object]] = []
with (SOURCE / "records.jsonl").open("rb") as source_records:
    for raw in source_records:
        split_match = re.search(rb'"split":"([^"]+)"', raw)
        if not split_match:
            raise SystemExit("split field missing")
        split = split_match.group(1).decode("ascii")
        if split == "final_eval":
            continue
        if split not in ("train", "validation"):
            raise SystemExit(f"unexpected split {split!r}")
        rows.append(json.loads(raw))

for split in ("train", "validation"):
    selected = [row for row in rows if row["split"] == split]
    payload = ("\n\n".join(str(row["text"]) for row in selected) + "\n").encode("ascii")
    (DATA / f"{split}.txt").write_bytes(payload)

generator_hash = hashlib.sha256((SOURCE / "generate_tranche.py").read_bytes()).hexdigest().upper()
source_manifest_hash = hashlib.sha256((SOURCE / "manifest.json").read_bytes()).hexdigest().upper()
manifest_records = []
for split in ("train", "validation"):
    path = DATA / f"{split}.txt"
    payload = path.read_bytes()
    selected = [row for row in rows if row["split"] == split]
    manifest_records.append(
        {
            "path": path.name,
            "split": split,
            "source_url": "https://github.com/LarityLabs/TERI/blob/main/research/cleanroom-synthetic-holyc-dolldoc-2026-11-29/v2/generate_tranche.py",
            "author": "Larity Labs; original task-directed synthetic examples generated from literals and deterministic rules",
            "license": "CC0-1.0 to the extent of rights held by Larity Labs; no exclusive claim to AI output or third-party rights",
            "rights_review": "cleared_for_training",
            "sha256": hashlib.sha256(payload).hexdigest().upper(),
            "source_generator_sha256": generator_hash,
            "source_manifest_sha256": source_manifest_hash,
            "record_ids": [row["id"] for row in selected],
            "record_count": len(selected),
        }
    )

manifest = {
    "schema_version": 1,
    "dataset_id": "teri-cleanroom-synthetic-holyc-dolldoc-v2-2026-11-29-continuation-input",
    "tokenizer_code": 1,
    "records": manifest_records,
    "final_eval": "intentionally omitted and never loaded by this preflight",
    "source_training_manifest_sha256": source_manifest_hash,
}
(DATA / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")

config = {
    "model": {"vocab_size": 128, "embed_dim": 128, "context_len": 64, "ff_dim": 256, "tokenizer_code": 1},
    "dataset_manifest": "data/manifest.json",
    "output_checkpoint": "should-not-be-created.pt",
    "metrics_log": "should-not-be-created.jsonl",
    "resume_checkpoint": str(ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"),
    "training": {
        "steps": 1,
        "batch_size": 16,
        "learning_rate": 0.0015,
        "minimum_learning_rate": 0.0002,
        "weight_decay": 0.01,
        "gradient_clip": 1.0,
        "seed": 20261129,
        "device": "cpu",
        "threads": 1,
        "schedule": "cosine",
        "schedule_total_steps": 1,
        "warmup_steps": 0,
        "checkpoint_interval": 1,
        "evaluation_interval": 1,
        "evaluation_batches": 1,
    },
}
(EXP / "preflight-config.json").write_text(json.dumps(config, sort_keys=True, indent=2) + "\n", encoding="utf-8")

print(
    f"selected records={len(rows)}; train={sum(row['split'] == 'train' for row in rows)}; "
    f"validation={sum(row['split'] == 'validation' for row in rows)}; final_eval parsed=0"
)
print(f"train bytes={(DATA / 'train.txt').stat().st_size}; validation bytes={(DATA / 'validation.txt').stat().st_size}")
print(f"resume preflight manifest sha256={hashlib.sha256((DATA / 'manifest.json').read_bytes()).hexdigest().upper()}")

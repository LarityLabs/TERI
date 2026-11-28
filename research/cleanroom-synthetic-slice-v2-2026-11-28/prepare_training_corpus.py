#!/usr/bin/env python3
"""Materialize per-domain split files and a trainer-compatible source manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "datasets" / "cleanroom-teri-synthetic-v2"
TRAINING_DATA_DIR = HERE / "training_data"
TRAINING_MANIFEST = HERE / "training_manifest.json"
CORPUS_MANIFEST = HERE / "corpus_manifest.json"
RECORDS_PATH = DATASET_DIR / "records.jsonl"
DOMAINS = ("general_language", "mathematics", "programming", "holyc", "doldoc")
SPLITS = ("train", "validation", "final_eval")
DATA_LICENSE = "CC0-1.0; Larity Labs dedicates any rights it holds; no exclusive copyright claim; see LICENSE-DATA.md"
SOURCE_URL = "https://github.com/LarityLabs/TERI/blob/main/research/cleanroom-synthetic-slice-v2-2026-11-28/generate_v2.py"
AUTHOR = "Larity Labs; AI-assisted deterministic generation by OpenAI Codex Luna subagent under user direction; exact serving snapshot unavailable"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def write_deterministic(path: Path, data: bytes, force: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        current = path.read_bytes()
        if current == data:
            return
        if not force:
            raise FileExistsError(f"refusing to overwrite nonmatching generated file: {path}")
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def build(force: bool = False) -> dict[str, Any]:
    source_manifest_bytes = CORPUS_MANIFEST.read_bytes()
    source_manifest = json.loads(source_manifest_bytes)
    if source_manifest.get("dataset_id") != "cleanroom-teri-synthetic-v2":
        raise ValueError("unexpected source dataset id")
    if source_manifest.get("rights_status") != "cleared_for_training":
        raise ValueError("source corpus is not root-reviewed for training")
    if source_manifest.get("external_materials") != []:
        raise ValueError("source corpus declares external material")
    records_bytes = RECORDS_PATH.read_bytes()
    if any(byte > 0x7F for byte in records_bytes):
        raise ValueError("source records must be ASCII")
    rows = [json.loads(line) for line in records_bytes.decode("ascii").splitlines() if line]
    if len(rows) != 1000:
        raise ValueError(f"expected 1000 records, found {len(rows)}")

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("rights_status") != "cleared_for_training":
            raise ValueError(f"record {row.get('id')} is not cleared for training")
        grouped[(row["split"], row["domain"])].append(row)

    manifest_records: list[dict[str, Any]] = []
    for split in SPLITS:
        for domain in DOMAINS:
            selected = sorted(grouped[(split, domain)], key=lambda item: (item["family_index"], item["variant"]))
            if not selected:
                raise ValueError(f"no records in {split}/{domain}")
            data = ("\n\n".join(row["text"] for row in selected) + "\n").encode("ascii")
            relative_path = f"training_data/{split}_{domain}.txt"
            write_deterministic(TRAINING_DATA_DIR / f"{split}_{domain}.txt", data, force)
            families = sorted({row["family"] for row in selected})
            record_hashes = {row["id"]: row["record_sha256"] for row in selected}
            manifest_records.append({
                "path": relative_path,
                "split": split,
                "sha256": sha(data),
                "source_url": SOURCE_URL,
                "author": AUTHOR,
                "license": DATA_LICENSE,
                "rights_review": "cleared_for_training",
                "domain": domain,
                "record_count": len(selected),
                "families": families,
                "record_ids": [row["id"] for row in selected],
                "record_sha256": record_hashes,
                "source_records_jsonl_sha256": sha(records_bytes),
                "source_corpus_manifest_sha256": sha(source_manifest_bytes),
                "source_generator_sha256": source_manifest["generator_sha256"].upper(),
            })

    manifest = {
        "schema_version": 1,
        "tokenizer_code": 1,
        "dataset_id": source_manifest["dataset_id"],
        "description": "AI-assisted synthetic dataset; no external training payload; CC0 dedication is limited to rights held by Larity Labs.",
        "source_corpus_manifest_sha256": sha(source_manifest_bytes),
        "source_records_jsonl_sha256": sha(records_bytes),
        "source_generator_sha256": source_manifest["generator_sha256"].upper(),
        "rights_review": source_manifest["rights_review_note"],
        "terms_scope_note": source_manifest["terms_scope_note"],
        "records": manifest_records,
    }
    rendered = (json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")
    write_deterministic(TRAINING_MANIFEST, rendered, force)
    return {
        "manifest": str(TRAINING_MANIFEST.relative_to(ROOT)),
        "manifest_sha256": sha(rendered),
        "source_records_jsonl_sha256": sha(records_bytes),
        "record_files": len(manifest_records),
        "record_counts": {
            split: sum(item["record_count"] for item in manifest_records if item["split"] == split)
            for split in SPLITS
        },
        "bytes": {
            item["path"]: (HERE / item["path"]).stat().st_size
            for item in manifest_records
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="replace nonmatching materialized files")
    args = parser.parse_args()
    result = build(force=args.force)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

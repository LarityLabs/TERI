#!/usr/bin/env python3
"""Build the TERI trainer-schema manifest without opening final_eval.txt.

The source manifest already records the final-evaluation payload hash.  This
builder binds that metadata into the trainer schema while reading only
train.txt and validation.txt for payload confirmation.  The trainer itself is
responsible for skipping final-evaluation bytes during training.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-wordnet-v1"
SOURCE_MANIFEST = DATA / "manifest.json"
RECORDS = DATA / "records.jsonl"
OUTPUT = DATA / "training_manifest.json"
SPLITS = ("train", "validation", "final_eval")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest().upper()


def main() -> None:
    source = json.loads(SOURCE_MANIFEST.read_text(encoding="ascii"))
    source_manifest_hash = digest(SOURCE_MANIFEST.read_bytes())
    records_hash = digest(RECORDS.read_bytes())
    split_hashes = {split: str(source["split_hashes"][split]).upper() for split in SPLITS}
    rows = [json.loads(line) for line in RECORDS.read_text(encoding="ascii").splitlines() if line]
    families = {split: sorted({str(row["source_family"]) for row in rows if row["split"] == split}) for split in SPLITS}
    if not all(families.values()):
        raise SystemExit("source record ledger has an empty family split")
    if set(families["train"]) & set(families["validation"]):
        raise SystemExit("train/validation family overlap")
    if set(families["train"]) & set(families["final_eval"]):
        raise SystemExit("train/final_eval family overlap")
    if set(families["validation"]) & set(families["final_eval"]):
        raise SystemExit("validation/final_eval family overlap")

    # Deliberately read only train/validation payloads.  final_eval.txt is
    # represented by the already-recorded source manifest hash below.
    for split in ("train", "validation"):
        actual = digest((DATA / f"{split}.txt").read_bytes())
        if actual != split_hashes[split]:
            raise SystemExit(f"{split} payload hash differs from source manifest")

    source_url = source["source"]["archive_url"]
    author = source["source"]["owner"]
    license_text = source["source"]["license_basis"]
    training_records = []
    for split in SPLITS:
        training_records.append(
            {
                "author": author,
                "family_count": len(families[split]),
                "license": license_text,
                "path": f"{split}.txt",
                "rights_review": "evaluation_only" if split == "final_eval" else "cleared_for_training",
                "sha256": split_hashes[split],
                "source_families": families[split],
                "source_url": source_url,
                "split": split,
            }
        )
    manifest = {
        "dataset_id": source["dataset_id"],
        "records": training_records,
        "rights_review": "WordNet source records are cleared for the stated training scope; final_eval is reserved and has not been consumed by a trainer/evaluator/scorer. Model-weight rights remain separate.",
        "schema_version": 1,
        "source_corpus_manifest_sha256": source_manifest_hash,
        "source_records_jsonl_sha256": records_hash,
        "source_revision": source["source"]["revision"],
        "split_hashes": split_hashes,
        "split_family_rule": source["family_split_rule"],
        "tokenizer_code": 1,
        "final_eval_payload_read_by_builder": False,
    }
    OUTPUT.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")
    print(json.dumps({"output": str(OUTPUT), "records": len(training_records), "final_eval_payload_read": False}, sort_keys=True))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify WordNet's trainer-schema manifest without opening final_eval.txt."""

from __future__ import annotations

import hashlib
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-wordnet-v1"
SPLITS = ("train", "validation", "final_eval")


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest().upper()


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def audit_loader_source() -> None:
    """Statically audit load_dataset without importing torch or reading data."""
    path = ROOT / "tools" / "teri_training.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    function = next((node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "load_dataset"), None)
    if function is None:
        fail("tools.teri_training.load_dataset is missing")
    body = ast.get_source_segment(source, function) or ""
    if "optimizer" in body.lower():
        fail("load_dataset unexpectedly contains optimizer activity")
    marker = 'if split == "final_eval":'
    if marker not in body or "continue" not in body[body.index(marker):]:
        fail("load_dataset does not explicitly skip final_eval payload reads")
    payload_read = "source_path.read_bytes()"
    if payload_read not in body or body.index(marker) > body.index(payload_read):
        fail("load_dataset payload-read ordering is not verifiable")


def main() -> None:
    source_path = DATA / "manifest.json"
    source = json.loads(source_path.read_text(encoding="ascii"))
    source_hash = digest(source_path.read_bytes())
    records_path = DATA / "records.jsonl"
    records_hash = digest(records_path.read_bytes())
    rows = [json.loads(line) for line in records_path.read_text(encoding="ascii").splitlines() if line]
    manifest = json.loads((DATA / "training_manifest.json").read_text(encoding="ascii"))
    if manifest.get("schema_version") != 1 or manifest.get("tokenizer_code") != 1:
        fail("trainer schema/tokenizer mismatch")
    if manifest.get("dataset_id") != source.get("dataset_id"):
        fail("dataset binding mismatch")
    if manifest.get("source_corpus_manifest_sha256") != source_hash:
        fail("source manifest hash binding mismatch")
    if manifest.get("source_records_jsonl_sha256") != records_hash:
        fail("records ledger hash binding mismatch")
    if manifest.get("final_eval_payload_read_by_builder") is not False:
        fail("builder final-eval read marker is not false")
    expected_hashes = {split: str(source["split_hashes"][split]).upper() for split in SPLITS}
    if manifest.get("split_hashes") != expected_hashes:
        fail("split hash metadata mismatch")

    expected_families = {split: sorted({str(row["source_family"]) for row in rows if row["split"] == split}) for split in SPLITS}
    actual_families = {item["split"]: item["source_families"] for item in manifest["records"]}
    if actual_families != expected_families:
        fail("family attribution mismatch")
    if set(expected_families["train"]) & set(expected_families["validation"]):
        fail("train/validation family overlap")
    if set(expected_families["train"]) & set(expected_families["final_eval"]):
        fail("train/final_eval family overlap")
    if set(expected_families["validation"]) & set(expected_families["final_eval"]):
        fail("validation/final_eval family overlap")

    entries = {item["split"]: item for item in manifest["records"]}
    if set(entries) != set(SPLITS):
        fail("trainer manifest does not contain exactly three splits")
    for split in SPLITS:
        item = entries[split]
        if item["path"] != f"{split}.txt" or item["sha256"] != expected_hashes[split]:
            fail(f"trainer record metadata mismatch: {split}")
        if item["rights_review"] != ("evaluation_only" if split == "final_eval" else "cleared_for_training"):
            fail(f"rights review mismatch: {split}")
        for key in ("source_url", "author", "license"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                fail(f"missing trainer source/rights field {key}: {split}")

    # This is intentionally the only payload-read loop: final_eval is not read.
    for split in ("train", "validation"):
        if digest((DATA / f"{split}.txt").read_bytes()) != expected_hashes[split]:
            fail(f"payload hash mismatch: {split}")

    # Do not import torch or call training. The static audit verifies that the
    # existing loader validates final_eval metadata, continues before the data
    # read, and contains no optimizer activity.
    audit_loader_source()

    print(json.dumps({"dataset": manifest["dataset_id"], "status": "PASS", "train_validation_payloads_verified": True, "final_eval_payload_read": False, "load_dataset_static_audit": "PASS", "optimizer_updates": 0}, sort_keys=True))


if __name__ == "__main__":
    main()

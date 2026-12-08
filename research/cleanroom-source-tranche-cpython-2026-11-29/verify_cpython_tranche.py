#!/usr/bin/env python3
"""Independent, read-only verifier for the CPython-source tranche."""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-cpython-v1"
SPLITS = ("train", "validation", "final_eval")
EXPECTED_FAMILIES = {
    "train": {"controlflow", "datastructures", "classes"},
    "validation": {"errors"},
    "final_eval": {"modules"},
}
THRESHOLD = 0.80
NOTICE_MARKER = re.compile(r"(?i)(copyright|licensed under|adapted from|taken from|courtesy of)")


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*|\d+|[^\sA-Za-z_0-9]", text))


def similarity(a: str, b: str) -> float:
    aa, bb = tokens(a), tokens(b)
    return len(aa & bb) / len(aa | bb) if aa or bb else 1.0


def main() -> None:
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="ascii"))
    if manifest["dataset_id"] != "teri-cpython-docs-code-v1":
        fail("wrong dataset id")
    if manifest["rights"].get("status") != "cleared_for_training":
        fail("project-reviewed code-record training status is missing")
    if "not determined" not in manifest["rights"].get("weight_rights", "").lower():
        fail("weight artifact rights must remain a separate review")
    src = manifest["sources"]
    if src["tag"] != "v3.13.18" or src["tag_identity"]["peeled_commit_sha"] != "0d4bd512fc429e3d4eacdd113c975e161f21644d":
        fail("source version identity drift")
    if src["tag_identity"]["tag_ref_object_sha"] != "c4aea32388690378deb747cd4afe01e3253f0696":
        fail("source tag object drift")

    sources = src["files"]
    if len(sources) != 6:
        fail("expected six pinned upstream files")
    for rel, row in sources.items():
        path = DATA / row["stored_path"]
        raw = path.read_bytes()
        if len(raw) != row["bytes"] or digest(raw) != row["sha256"]:
            fail(f"upstream file hash/size mismatch: {rel}")
        if f"/v3.13.18/{rel}" not in row["url"]:
            fail(f"unversioned or unexpected source URL: {rel}")

    license_bytes = (DATA / "notices" / "CPython-Doc-license-v3.13.18.rst").read_bytes()
    source_license = (DATA / sources["Doc/license.rst"]["stored_path"]).read_bytes()
    if license_bytes != source_license:
        fail("preserved license notice differs from pinned source license file")
    license_text = license_bytes.decode("utf-8")
    if "Starting with Python 3.8.6" not in license_text or "Zero-Clause BSD license" not in license_text:
        fail("dual-license scope evidence is absent from preserved official notice")

    rows = [json.loads(line) for line in (DATA / "records.jsonl").read_text(encoding="ascii").splitlines() if line]
    if len(rows) != manifest["counts"]["records_total"]:
        fail("record count differs from manifest")
    if not rows:
        fail("empty tranche")
    ids: set[str] = set()
    by_split = {split: [] for split in SPLITS}
    for row in rows:
        if row["id"] in ids:
            fail("duplicate record id")
        ids.add(row["id"])
        if row.get("rights_status") != "cleared_for_training":
            fail(f"record lacks reviewed training status: {row['id']}")
        text = row["text"]
        raw = text.encode("ascii")
        if digest(raw) != row["text_sha256"]:
            fail(f"record hash mismatch: {row['id']}")
        if not text.endswith("\n") or "\r" in text or not text.strip():
            fail(f"normalization mismatch: {row['id']}")
        try:
            ast.parse(text)
        except SyntaxError as exc:
            fail(f"not standalone Python syntax ({row['id']}): {exc}")
        if NOTICE_MARKER.search(text):
            fail(f"notice/adaptation marker requires manual rights review: {row['id']}")
        if row["source_file_sha256"] != sources[row["source_path"]]["sha256"]:
            fail(f"record/source hash binding mismatch: {row['id']}")
        if row["source_tag"] != "v3.13.18" or row["source_commit"] != src["tag_identity"]["peeled_commit_sha"]:
            fail(f"record source version mismatch: {row['id']}")
        split = row["split"]
        if split not in by_split:
            fail(f"unknown split: {split}")
        by_split[split].append(row)

    for split in SPLITS:
        families = {row["family"] for row in by_split[split]}
        if families != EXPECTED_FAMILIES[split]:
            fail(f"family split mismatch for {split}: {sorted(families)}")
        payload = "\n".join(row["text"].rstrip("\n") for row in by_split[split])
        if payload:
            payload += "\n"
        raw_file = (DATA / f"{split}.txt").read_bytes()
        if raw_file != payload.encode("ascii"):
            fail(f"split file does not reconstruct from records: {split}")
        if digest(raw_file) != manifest["split_hashes"][split]:
            fail(f"split file hash mismatch: {split}")
        if any(byte > 127 for byte in raw_file):
            fail(f"non-ASCII byte in {split}")
        if len(raw_file) != manifest["counts"]["bytes_by_split"][split]:
            fail(f"split byte count mismatch: {split}")

    families_seen: dict[str, str] = {}
    for split, split_rows in by_split.items():
        for row in split_rows:
            prior = families_seen.setdefault(row["family"], split)
            if prior != split:
                fail(f"family crosses splits: {row['family']}")
    for i, left in enumerate(rows):
        for right in rows[i + 1:]:
            if similarity(left["text"], right["text"]) >= THRESHOLD:
                fail(f"near duplicate threshold violated: {left['id']} / {right['id']}")

    excluded = [json.loads(line) for line in (DATA / "excluded_records.jsonl").read_text(encoding="ascii").splitlines() if line]
    if len(excluded) != manifest["counts"]["excluded_syntax_or_nonascii"] + manifest["counts"]["excluded_exact_or_near_duplicates"]:
        fail("excluded record count mismatch")
    if any("text" in item for item in excluded):
        fail("excluded-record audit unexpectedly contains source text")

    for rel_path, expected in manifest["output_hashes"].items():
        if digest((DATA / rel_path).read_bytes()) != expected:
            fail(f"output hash mismatch: {rel_path}")

    training_manifest = json.loads((DATA / "training_manifest.json").read_text(encoding="ascii"))
    if training_manifest.get("source_corpus_manifest_sha256") != digest((DATA / "manifest.json").read_bytes()).upper():
        fail("training manifest is not bound to the source corpus manifest")
    if training_manifest.get("source_records_jsonl_sha256") != manifest["output_hashes"]["records.jsonl"].upper():
        fail("training manifest does not bind the source records ledger")
    expected_training_records = {
        "train": "cleared_for_training",
        "validation": "cleared_for_training",
        "final_eval": "evaluation_only",
    }
    if {item["split"]: item["rights_review"] for item in training_manifest["records"]} != expected_training_records:
        fail("training/evaluation rights split is incorrect")
    for item in training_manifest["records"]:
        path = DATA / item["path"]
        if digest(path.read_bytes()).upper() != item["sha256"].upper():
            fail(f"trainer input manifest hash mismatch: {item['path']}")

    print(f"PASS: {len(sources)} upstream source hashes and preserved CPython license notice.")
    print(f"PASS: {len(rows)} record hashes, syntax, provenance bindings, and ASCII split payloads.")
    print("PASS: no copyright/license/adaptation marker appears in an included code record.")
    print("PASS: fixed family-separated splits, exact overlap, and Jaccard near-duplicate threshold.")
    print("LIMIT: local verifier does not independently contact GitHub; official tag identity was resolved during acquisition.")


if __name__ == "__main__":
    main()

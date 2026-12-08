#!/usr/bin/env python3
"""Offline verifier for the bounded WordNet language/mathematics tranche."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-wordnet-v1"
SPLITS = ("train", "validation", "final_eval")
POS_FILES = ("data.noun", "data.verb", "data.adj", "data.adv")
MATH_LEXFILES = {
    "noun.attribute", "noun.cognition", "noun.number", "noun.quantity",
    "noun.relation", "noun.shape", "verb.change", "verb.stative",
}
MATH_TERM = re.compile(
    r"\b(?:algebra|angle|area|arithmetic|axis|calculus|circle|coefficient|"
    r"combinator|complex|coordinate|cube|decimal|denominator|derivative|"
    r"diameter|equation|exponent|factor|fraction|function|geometry|graph|"
    r"integer|integral|logarithm|matrix|mean|median|modulus|numerator|"
    r"number|numerical|parabola|perimeter|permutation|polynomial|prime|"
    r"probability|product|quotient|radius|ratio|root|sequence|series|"
    r"sine|slope|square|statistic|sum|theorem|triangle|variable|vector|"
    r"vertex|volume|zero)\b", re.IGNORECASE,
)
NOTICE_MARKER = re.compile(r"(?i)(copyright|all rights reserved|licensed under|adapted from|taken from|courtesy of|third[- ]party|public domain|source:)")


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def split_for_family(family: str) -> str:
    if family == "noun.quantity":
        return "final_eval"
    if family == "noun.relation":
        return "validation"
    bucket = int(hashlib.sha256(("wordnet-family-v1:" + family).encode("ascii")).hexdigest()[:8], 16) % 10
    return "final_eval" if bucket == 0 else "validation" if bucket in (1, 2) else "train"


def main() -> None:
    manifest = json.loads((DATA / "manifest.json").read_text(encoding="ascii"))
    if manifest.get("dataset_id") != "teri-wordnet-language-math-v1":
        fail("wrong dataset id")
    if manifest.get("status") != "source_records_cleared_for_training_pending_weight_review":
        fail("unexpected rights status")
    source = manifest["source"]
    archive = DATA / "upstream" / "WordNet-3.0.tar.gz"
    if archive.stat().st_size != source["archive_bytes"] or digest(archive.read_bytes()) != source["archive_sha256"]:
        fail("archive hash/size mismatch")
    notice = DATA / "notices" / "WORDNET-LICENSE.txt"
    if digest(notice.read_bytes()) != source["files"]["LICENSE"]["sha256"]:
        fail("license notice hash mismatch")
    source_bytes: dict[str, bytes] = {}
    for rel, info in source["files"].items():
        if rel == "LICENSE":
            continue
        path = DATA / "sources" / "wordnet-3.0" / rel
        raw = path.read_bytes()
        if len(raw) != info["bytes"] or digest(raw) != info["sha256"]:
            fail(f"source hash/size mismatch: {rel}")
        source_bytes[rel] = raw

    rows = [json.loads(line) for line in (DATA / "records.jsonl").read_text(encoding="ascii").splitlines() if line]
    if len(rows) != manifest["counts"]["records_total"] or not rows:
        fail("record count mismatch or empty tranche")
    by_split = {split: [] for split in SPLITS}
    ids: set[str] = set()
    text_hashes: set[str] = set()
    families: dict[str, set[str]] = {split: set() for split in SPLITS}
    for row in rows:
        rid = row["id"]
        if rid in ids:
            fail(f"duplicate id: {rid}")
        ids.add(rid)
        if row.get("rights_status") != "cleared_for_training_source_records":
            fail(f"rights status missing: {rid}")
        if row.get("expected_answer_check") != "not_applicable_lexical_record":
            fail(f"unexpected answer-check state: {rid}")
        text = row["text"]
        raw_text = text.encode("utf-8")
        if digest(raw_text) != row["text_sha256"] or not text.endswith("\n") or "\r" in text:
            fail(f"text hash/normalization mismatch: {rid}")
        if NOTICE_MARKER.search(text):
            fail(f"notice-marker record requires manual review: {rid}")
        split = row["split"]
        if split not in by_split or split_for_family(row["source_family"]) != split:
            fail(f"family split mismatch: {rid}")
        families[split].add(row["source_family"])
        source_path = row["source_path"]
        raw_file = source_bytes[source_path]
        start, end = row["source_byte_start"], row["source_byte_end"]
        source_line = raw_file[start:end]
        if digest(source_line) != row["source_raw_line_sha256"]:
            fail(f"source line hash mismatch: {rid}")
        decoded = source_line.decode("ascii").rstrip("\r\n")
        if " | " not in decoded:
            fail(f"source boundary is not a synset line: {rid}")
        _, gloss = decoded.split(" | ", 1)
        if gloss.strip() not in text:
            fail(f"gloss was not retained: {rid}")
        expected_domain = "mathematics" if row["source_family"] in MATH_LEXFILES and MATH_TERM.search(decoded) else "general_language"
        if row["domain"] != expected_domain:
            fail(f"domain classifier mismatch: {rid}")
        if row["text_sha256"] in text_hashes:
            fail(f"duplicate text hash: {rid}")
        text_hashes.add(row["text_sha256"])
        by_split[split].append(row)

    if families["train"] & families["validation"] or families["train"] & families["final_eval"] or families["validation"] & families["final_eval"]:
        fail("source families overlap across splits")
    for split in SPLITS:
        payload = "".join(row["text"] for row in by_split[split]).encode("utf-8")
        path = DATA / f"{split}.txt"
        if path.read_bytes() != payload or digest(payload) != manifest["split_hashes"][split]:
            fail(f"split payload/hash mismatch: {split}")
        counts = {domain: sum(row["domain"] == domain for row in by_split[split]) for domain in ("general_language", "mathematics")}
        if counts != manifest["counts"]["by_split"][split]:
            fail(f"split counts mismatch: {split}")
    print(json.dumps({"dataset": manifest["dataset_id"], "records": len(rows), "status": "PASS", "expected_answer_checks": "not_applicable_lexical_record"}, sort_keys=True))


if __name__ == "__main__":
    main()

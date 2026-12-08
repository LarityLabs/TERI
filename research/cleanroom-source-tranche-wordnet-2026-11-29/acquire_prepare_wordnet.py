#!/usr/bin/env python3
"""Acquire and prepare a bounded WordNet 3.0 language/mathematics tranche.

The only upstream material selected here is Princeton WordNet 3.0 database
records.  The source archive and the exact LICENSE notice are retained under
the ignored dataset intake directory.  Records are reconstructed from one
ASCII source line, then selected by deterministic source-family and record
hash rules.  No model training or tuning is performed.
"""

from __future__ import annotations

import hashlib
import json
import re
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "datasets" / "cleanroom-teri-wordnet-v1"
UPSTREAM = DATA / "upstream"
SOURCE_ROOT = DATA / "sources" / "wordnet-3.0"
NOTICE_DIR = DATA / "notices"
ARCHIVE = UPSTREAM / "WordNet-3.0.tar.gz"
SOURCE_URL = "https://wordnetcode.princeton.edu/3.0/WordNet-3.0.tar.gz"
ARCHIVE_SHA256 = "640db279c949a88f61f851dd54ebbb22d003f8b90b85267042ef85a3781d3a52"
ARCHIVE_BYTES = 11537239
SOURCE_REVISION = "WordNet-3.0"

POS_FILES = ("data.noun", "data.verb", "data.adj", "data.adv")
SOURCE_FILES = ("dict/lexnames", *(f"dict/{name}" for name in POS_FILES))
MATH_LEXFILES = {
    "noun.attribute",
    "noun.cognition",
    "noun.number",
    "noun.quantity",
    "noun.relation",
    "noun.shape",
    "verb.change",
    "verb.stative",
}
MATH_TERM = re.compile(
    r"\b(?:algebra|angle|area|arithmetic|axis|calculus|circle|coefficient|"
    r"combinator|complex|coordinate|cube|decimal|denominator|derivative|"
    r"diameter|equation|exponent|factor|fraction|function|geometry|graph|"
    r"integer|integral|logarithm|matrix|mean|median|modulus|numerator|"
    r"number|numerical|parabola|perimeter|permutation|polynomial|prime|"
    r"probability|product|quotient|radius|ratio|root|sequence|series|"
    r"sine|slope|square|statistic|sum|theorem|triangle|variable|vector|"
    r"vertex|volume|zero)\b",
    re.IGNORECASE,
)
NOTICE_MARKER = re.compile(
    r"(?i)(copyright|all rights reserved|licensed under|adapted from|"
    r"taken from|courtesy of|third[- ]party|public domain|source:)"
)
SPLITS = ("train", "validation", "final_eval")
SPLIT_QUOTAS = {
    "train": {"general_language": 600, "mathematics": 200},
    "validation": {"general_language": 120, "mathematics": 60},
    "final_eval": {"general_language": 120, "mathematics": 60},
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "TERI-wordnet-source-intake/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def acquire_archive() -> None:
    UPSTREAM.mkdir(parents=True, exist_ok=True)
    raw = ARCHIVE.read_bytes() if ARCHIVE.exists() else get(SOURCE_URL)
    if len(raw) != ARCHIVE_BYTES or sha256(raw) != ARCHIVE_SHA256:
        raise RuntimeError("WordNet archive size/hash mismatch; stop for source review")
    if not ARCHIVE.exists():
        ARCHIVE.write_bytes(raw)


def extract_sources() -> dict[str, dict[str, object]]:
    SOURCE_ROOT.mkdir(parents=True, exist_ok=True)
    NOTICE_DIR.mkdir(parents=True, exist_ok=True)
    observed: dict[str, dict[str, object]] = {}
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        members = {member.name: member for member in archive.getmembers()}
        for rel in SOURCE_FILES:
            name = f"{SOURCE_REVISION}/{rel}"
            member = members.get(name)
            if member is None or not member.isfile():
                raise RuntimeError(f"missing source member: {name}")
            raw = archive.extractfile(member).read()  # type: ignore[union-attr]
            target = SOURCE_ROOT / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and target.read_bytes() != raw:
                raise RuntimeError(f"cached source differs from archive: {rel}")
            target.write_bytes(raw)
            observed[rel] = {"bytes": len(raw), "sha256": sha256(raw)}
        license_member = members.get(f"{SOURCE_REVISION}/LICENSE")
        if license_member is None:
            raise RuntimeError("WordNet LICENSE member is missing")
        license_raw = archive.extractfile(license_member).read()  # type: ignore[union-attr]
        notice = NOTICE_DIR / "WORDNET-LICENSE.txt"
        if notice.exists() and notice.read_bytes() != license_raw:
            raise RuntimeError("cached WordNet license notice differs from archive")
        notice.write_bytes(license_raw)
        observed["LICENSE"] = {"bytes": len(license_raw), "sha256": sha256(license_raw)}
    return observed


def parse_lexnames(raw: bytes) -> dict[int, str]:
    result: dict[int, str] = {}
    for line in raw.decode("ascii").splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].isdigit():
            result[int(fields[0])] = fields[1]
    return result


def parse_records(files: dict[str, bytes], lexnames: dict[int, str]) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for rel in (f"dict/{name}" for name in POS_FILES):
        raw_file = files[rel]
        pos = rel.rsplit(".", 1)[1]
        byte_cursor = 0
        for line_number, raw_line in enumerate(raw_file.splitlines(keepends=True), 1):
            start = byte_cursor
            byte_cursor += len(raw_line)
            line = raw_line.decode("ascii").rstrip("\r\n")
            if not line or line.startswith("  ") or " | " not in line:
                continue
            encoded, gloss = line.split(" | ", 1)
            fields = encoded.split()
            if len(fields) < 5 or not fields[0].isdigit() or not fields[1].isdigit():
                continue
            offset = fields[0]
            lexname = lexnames.get(int(fields[1]))
            if lexname is None:
                raise RuntimeError(f"unknown lexicographer index in {rel}:{line_number}")
            word_count = int(fields[3], 16)
            words = []
            cursor = 4
            for _ in range(word_count):
                if cursor + 1 >= len(fields):
                    raise RuntimeError(f"malformed word list in {rel}:{line_number}")
                words.append(fields[cursor].replace("_", " "))
                cursor += 2
            if not words or not gloss.strip() or NOTICE_MARKER.search(line):
                continue
            domain = "mathematics" if lexname in MATH_LEXFILES and MATH_TERM.search(line) else "general_language"
            text = f"{'; '.join(words)} — {gloss.strip()}\n"
            records.append(
                {
                    "id": f"{pos}-{offset}",
                    "source_path": rel,
                    "source_revision": SOURCE_REVISION,
                    "source_line": line_number,
                    "source_byte_start": start,
                    "source_byte_end": start + len(raw_line),
                    "source_raw_line_sha256": sha256(raw_line),
                    "source_family": lexname,
                    "domain": domain,
                    "text": text,
                    "text_sha256": sha256(text.encode("utf-8")),
                    "rights_status": "cleared_for_training_source_records",
                    "expected_answer_check": "not_applicable_lexical_record",
                }
            )
    return records


def split_for_family(family: str) -> str:
    # Keep explicit mathematical families represented in every held-out split;
    # each family still belongs to exactly one split.
    if family == "noun.quantity":
        return "final_eval"
    if family == "noun.relation":
        return "validation"
    bucket = int(hashlib.sha256(("wordnet-family-v1:" + family).encode("ascii")).hexdigest()[:8], 16) % 10
    if bucket == 0:
        return "final_eval"
    if bucket in (1, 2):
        return "validation"
    return "train"


def write_dataset(records: list[dict[str, object]], source_info: dict[str, dict[str, object]]) -> None:
    # Remove any duplicate transformed record deterministically, retaining the first source occurrence.
    seen_text: set[str] = set()
    candidates: list[dict[str, object]] = []
    excluded: list[dict[str, object]] = []
    for row in records:
        text_hash = str(row["text_sha256"])
        if text_hash in seen_text:
            excluded.append({"id": row["id"], "reason": "duplicate_transformed_text", "text_sha256": text_hash})
            continue
        seen_text.add(text_hash)
        row = dict(row)
        row["split"] = split_for_family(str(row["source_family"]))
        row["source_file_sha256"] = source_info[str(row["source_path"])] ["sha256"]
        candidates.append(row)

    selected: list[dict[str, object]] = []
    for split in SPLITS:
        for domain in ("general_language", "mathematics"):
            pool = [row for row in candidates if row["split"] == split and row["domain"] == domain]
            pool.sort(key=lambda row: (str(row["text_sha256"]), str(row["id"])))
            selected.extend(pool[: SPLIT_QUOTAS[split][domain]])
    selected.sort(key=lambda row: (SPLITS.index(str(row["split"])), str(row["source_path"]), int(row["source_line"])))
    selected_ids = {str(row["id"]) for row in selected}
    for row in candidates:
        if str(row["id"]) not in selected_ids:
            excluded.append({"id": row["id"], "reason": "bounded_quota", "domain": row["domain"], "split": row["split"]})

    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "records.jsonl").write_text("".join(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n" for row in selected), encoding="ascii")
    (DATA / "exclusions.jsonl").write_text("".join(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n" for row in excluded), encoding="ascii")
    split_hashes: dict[str, str] = {}
    counts: dict[str, dict[str, int]] = {}
    for split in SPLITS:
        rows = [row for row in selected if row["split"] == split]
        payload = "".join(str(row["text"]) for row in rows).encode("utf-8")
        (DATA / f"{split}.txt").write_bytes(payload)
        split_hashes[split] = sha256(payload)
        counts[split] = {domain: sum(row["domain"] == domain for row in rows) for domain in ("general_language", "mathematics")}
    manifest = {
        "dataset_id": "teri-wordnet-language-math-v1",
        "status": "source_records_cleared_for_training_pending_weight_review",
        "source": {
            "title": "WordNet 3.0",
            "owner": "Princeton University",
            "archive_url": SOURCE_URL,
            "revision": SOURCE_REVISION,
            "archive_bytes": ARCHIVE_BYTES,
            "archive_sha256": ARCHIVE_SHA256,
            "files": source_info,
            "license_notice": "notices/WORDNET-LICENSE.txt",
            "license_basis": "Princeton WordNet License: permission to use, copy, modify and distribute the software and database and documentation for any purpose without fee or royalty, with notice/disclaimer preservation and no Princeton advertising use.",
        },
        "scope": {
            "selected_material": "one-line synset records reconstructed from dict/data.noun, data.verb, data.adj and data.adv; lemmas plus gloss",
            "math_classifier": "bounded lexicographer-file and explicit-term rule in acquire_prepare_wordnet.py",
            "excluded": "source comments, malformed lines, notice-marker lines, duplicate transformed text, and records beyond deterministic per-split/domain quotas",
            "expected_answer_checks": "not applicable: WordNet records are lexical definitions, not question/answer examples; verifier independently checks source reconstruction and hashes",
        },
        "counts": {"records_total": len(selected), "by_split": counts, "excluded_total": len(excluded)},
        "split_hashes": split_hashes,
        "family_split_rule": "noun.quantity forced final_eval and noun.relation forced validation for math coverage; other families use sha256('wordnet-family-v1:' + source_family) first 8 hex modulo 10: 0 final_eval, 1-2 validation, 3-9 train",
        "rights": {
            "source_records": "cleared_for_training_source_records",
            "weight_artifacts": "not determined by source license; separate review required",
            "limitations": "WordNet license covers the selected database; this bounded scan does not prove absence of external overlap or settle model-weight rights.",
        },
    }
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="ascii")


def main() -> None:
    acquire_archive()
    source_info = extract_sources()
    files = {rel: (SOURCE_ROOT / rel).read_bytes() for rel in SOURCE_FILES}
    lexnames = parse_lexnames(files["dict/lexnames"])
    records = parse_records(files, lexnames)
    write_dataset(records, source_info)
    print(json.dumps({"dataset": "teri-wordnet-language-math-v1", "records_scanned": len(records), "output": str(DATA)}, sort_keys=True))


if __name__ == "__main__":
    main()

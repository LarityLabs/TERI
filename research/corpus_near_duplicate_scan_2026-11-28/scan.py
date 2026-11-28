#!/usr/bin/env python3
"""Deterministic raw-byte train/test similarity scan for the historical TERI corpus."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from rapidfuzz import fuzz, __version__ as rapidfuzz_version
from rapidfuzz.distance import Levenshtein


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "baseline" / "Aiwnios-main.zip"
MANIFEST = ROOT / "baseline" / "TERRY-v003" / "manifest.json"
OUT = Path(__file__).resolve().parent
THRESHOLD = 0.80
SHINGLE_SIZE = 16


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def shingle_jaccard(a: bytes, b: bytes) -> float:
    """Independent validation metric: Jaccard over distinct contiguous 16-byte shingles."""
    def shingles(value: bytes) -> set[bytes]:
        if len(value) < SHINGLE_SIZE:
            return {value} if value else set()
        return {value[i : i + SHINGLE_SIZE] for i in range(len(value) - SHINGLE_SIZE + 1)}

    sa, sb = shingles(a), shingles(b)
    union = sa | sb
    return (len(sa & sb) / len(union)) if union else 1.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()

    records = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise SystemExit("manifest must be a JSON list")

    files: dict[str, tuple[bytes, str]] = {}
    with zipfile.ZipFile(args.archive, "r") as zf:
        for path, expected_hash, split, expected_size in records:
            if split not in {"train", "test"}:
                raise SystemExit(f"unexpected split {split!r} for {path}")
            data = zf.read(path)
            if len(data) != expected_size or sha256(data) != expected_hash:
                raise SystemExit(f"archive bytes do not match manifest: {path}")
            files[path] = (data, split)

    train = sorted(path for path, (_, split) in files.items() if split == "train")
    test = sorted(path for path, (_, split) in files.items() if split == "test")
    if len(files) != 558 or len(train) != 508 or len(test) != 50:
        raise SystemExit(f"unexpected corpus dimensions: {len(train)} train, {len(test)} test")

    scored = 0
    pairs: list[dict[str, object]] = []
    for test_path in test:
        test_bytes = files[test_path][0]
        for train_path in train:
            train_bytes = files[train_path][0]
            scored += 1
            # fuzz.ratio returns normalized Indel similarity in [0, 100]; convert
            # to [0, 1] for the threshold. Its C++ implementation keeps this bounded.
            ratio = fuzz.ratio(train_bytes, test_bytes) / 100.0
            if ratio >= THRESHOLD:
                pairs.append({
                    "train_path": train_path,
                    "test_path": test_path,
                    "train_sha256": sha256(train_bytes),
                    "test_sha256": sha256(test_bytes),
                    "train_bytes": len(train_bytes),
                    "test_bytes": len(test_bytes),
                    "sequence_ratio": f"{ratio:.8f}",
                    "levenshtein_similarity": f"{Levenshtein.normalized_similarity(train_bytes, test_bytes):.8f}",
                    "16byte_shingle_jaccard": f"{shingle_jaccard(train_bytes, test_bytes):.8f}",
                })

    args.output.mkdir(parents=True, exist_ok=True)
    csv_path = args.output / "high_similarity_pairs.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "train_path", "test_path", "train_sha256", "test_sha256",
            "train_bytes", "test_bytes", "sequence_ratio", "levenshtein_similarity",
            "16byte_shingle_jaccard",
        ])
        writer.writeheader()
        writer.writerows(pairs)

    print(json.dumps({
        "archive": str(args.archive),
        "manifest": str(args.manifest),
        "archive_sha256": sha256(args.archive.read_bytes()),
        "manifest_sha256": sha256(args.manifest.read_bytes()),
        "python": sys.version,
        "rapidfuzz": rapidfuzz_version,
        "files": len(files),
        "train": len(train),
        "test": len(test),
        "cross_split_pairs_scanned": scored,
        "full_sequence_ratio_evaluated": scored,
        "threshold": THRESHOLD,
        "high_similarity_pairs": pairs,
        "csv": str(csv_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

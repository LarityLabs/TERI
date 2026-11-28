#!/usr/bin/env python3
"""Capture or verify a path/size/SHA-256 inventory for a TERI workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Iterator


CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest().upper()


def files_under(root: Path) -> Iterator[tuple[str, Path]]:
    root = root.resolve()
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        directories[:] = sorted(
            name for name in directories if not (Path(current) / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = Path(current) / filename
            if path.is_symlink():
                raise RuntimeError(f"symlink encountered; inventory it explicitly: {path}")
            yield path.relative_to(root).as_posix(), path


def inventory_record(item: tuple[str, Path]) -> dict[str, object]:
    relative, path = item
    return {"path": relative, "bytes": path.stat().st_size, "sha256": sha256_file(path)}


def verify_record(destination: Path, item: dict[str, object]) -> tuple[str, object]:
    relative = str(item["path"])
    path = (destination / Path(relative)).resolve()
    try:
        path.relative_to(destination)
    except ValueError as error:
        raise ValueError(f"inventory path escapes destination: {relative}") from error
    if not path.is_file():
        return "missing", relative
    size = path.stat().st_size
    digest = sha256_file(path)
    if size != item.get("bytes") or digest != item.get("sha256"):
        return "mismatched", {"path": relative, "expected_bytes": item.get("bytes"),
                              "actual_bytes": size, "expected_sha256": item.get("sha256"),
                              "actual_sha256": digest}
    return "verified", size


def capture(root: Path, output: Path) -> int:
    root = root.resolve()
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    paths = list(files_under(root))
    total_bytes = 0
    temporary = output.with_suffix(output.suffix + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            with ThreadPoolExecutor(max_workers=12) as executor:
                count = 0
                for record in executor.map(inventory_record, paths, chunksize=32):
                    stream.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
                    count += 1
                    total_bytes += int(record["bytes"])
                    if count % 5000 == 0:
                        print(f"captured={count}/{len(paths)} bytes={total_bytes}", file=sys.stderr, flush=True)
        os.replace(temporary, output)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    print(json.dumps({"status": "captured", "root": str(root), "files": len(paths),
                      "total_bytes": total_bytes, "inventory": str(output)}, indent=2))
    return 0


def verify(inventory: Path, destination: Path, report: Path) -> int:
    destination = destination.resolve()
    expected: list[dict[str, object]] = []
    with inventory.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                item = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"invalid inventory JSON at line {line_number}: {error}") from error
            if not isinstance(item, dict) or not isinstance(item.get("path"), str):
                raise ValueError(f"invalid inventory record at line {line_number}")
            expected.append(item)

    missing: list[str] = []
    mismatched: list[dict[str, object]] = []
    total_bytes = 0
    with ThreadPoolExecutor(max_workers=12) as executor:
        for index, (status, value) in enumerate(
            executor.map(lambda item: verify_record(destination, item), expected, chunksize=32),
            start=1,
        ):
            if status == "missing":
                missing.append(str(value))
            elif status == "mismatched":
                mismatched.append(value)  # type: ignore[arg-type]
            else:
                total_bytes += int(value)
            if index % 5000 == 0:
                print(f"verified={index}/{len(expected)}", file=sys.stderr, flush=True)

    result = {
        "status": "verified" if not missing and not mismatched else "failed",
        "destination": str(destination),
        "expected_files": len(expected),
        "verified_bytes": total_bytes,
        "missing_count": len(missing),
        "mismatch_count": len(mismatched),
        "missing": missing[:100],
        "mismatched": mismatched[:100],
    }
    report = report.resolve()
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "verified" else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    capture_parser = subparsers.add_parser("capture")
    capture_parser.add_argument("--root", type=Path, required=True)
    capture_parser.add_argument("--output", type=Path, required=True)
    verify_parser = subparsers.add_parser("verify")
    verify_parser.add_argument("--inventory", type=Path, required=True)
    verify_parser.add_argument("--destination", type=Path, required=True)
    verify_parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "capture":
        return capture(args.root, args.output)
    return verify(args.inventory, args.destination, args.report)


if __name__ == "__main__":
    raise SystemExit(main())

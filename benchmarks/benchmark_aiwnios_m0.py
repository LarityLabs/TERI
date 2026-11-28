#!/usr/bin/env python3
"""Measure end-to-end TERRY v0.0.3 inference under the local Aiwnios build.

This reports process wall time for startup plus a fixed 64-token greedy run.
It does not isolate kernel time or establish original TempleOS performance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_DIR = ROOT / "experiments" / "m0-reproduction" / "aiwnios-run"
DEFAULT_EXECUTABLE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
TOKEN_RE = re.compile(r"^TOKEN\s+-?\d+\s*$", re.MULTILINE)
WEIGHT_RE = re.compile(r"^WEIGHT_OK\s+(\d+)\s*$", re.MULTILINE)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def run_once(executable: Path, run_dir: Path, timeout: float) -> dict[str, Any]:
    env = os.environ.copy()
    mingw_bin = ROOT / "toolchain" / "msys64" / "mingw64" / "bin"
    env["PATH"] = str(mingw_bin) + os.pathsep + env.get("PATH", "")
    command = [
        str(executable),
        "-t",
        run_dir.as_posix(),
        "-c",
        "Terry.HC",
    ]
    start = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=run_dir,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    elapsed = time.perf_counter() - start
    log = completed.stdout
    return {
        "command": command,
        "wall_seconds": elapsed,
        "process_exit_code": completed.returncode,
        "generated_token_lines": len(TOKEN_RE.findall(log)),
        "weight_bytes_markers": [int(value) for value in WEIGHT_RE.findall(log)],
        "log": log,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--executable", type=Path, default=DEFAULT_EXECUTABLE)
    parser.add_argument(
        "--log",
        type=Path,
        default=ROOT / "experiments" / "m0-reproduction" / "aiwnios-run.log",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "experiments" / "m0-reproduction" / "aiwnios-benchmark.json",
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")

    executable = args.executable.resolve()
    run_dir = args.run_dir.resolve()
    expected_metadata_path = ROOT / "evaluation" / "m0_expected_metadata.json"
    expected = json.loads(expected_metadata_path.read_text(encoding="utf-8"))
    expected_weight_hash = expected["weights"]["sha256"].upper()
    expected_weight_bytes = int(expected["weights"]["size_bytes"])
    model_path = run_dir / "terry.bin"
    if not executable.is_file() or not run_dir.is_dir() or not model_path.is_file():
        print("Aiwnios executable, run directory, or model file is missing", file=sys.stderr)
        return 2

    model_hash = sha256_file(model_path)
    if model_hash != expected_weight_hash or model_path.stat().st_size != expected_weight_bytes:
        print("Run-directory model does not match frozen v0.0.3 weight metadata", file=sys.stderr)
        return 2

    runs: list[dict[str, Any]] = []
    try:
        for _ in range(args.repeats):
            runs.append(run_once(executable, run_dir, args.timeout))
    except subprocess.TimeoutExpired as error:
        print(f"Aiwnios exceeded timeout {error.timeout}s", file=sys.stderr)
        return 2

    last_log = runs[-1].pop("log")
    args.log.parent.mkdir(parents=True, exist_ok=True)
    args.log.write_text(last_log, encoding="utf-8", newline="\n")
    times = [run["wall_seconds"] for run in runs]
    expected_token_count = int(expected["reference"]["token_count"])
    failed = [
        index
        for index, run in enumerate(runs, start=1)
        if run["process_exit_code"] != 0
        or run["generated_token_lines"] != expected_token_count
        or run["weight_bytes_markers"] != [expected_weight_bytes]
    ]
    report = {
        "schema_version": 1,
        "experiment_id": "TERI-M0-AIWNIIOS-INFERENCE-20261128",
        "status": "pass" if not failed else "fail",
        "timing_scope": "process startup plus boot plus 64 greedy tokens; wall clock",
        "host": {
            "platform": sys.platform,
            "python_executable": sys.executable,
        },
        "executable": {
            "path": str(executable),
            "sha256": sha256_file(executable),
        },
        "weights": {
            "path": str(model_path),
            "sha256": model_hash,
            "size_bytes": model_path.stat().st_size,
            "copied_weight_hash_matches_frozen_metadata": True,
        },
        "repetitions": runs,
        "summary": {
            "repeats": len(times),
            "minimum_wall_seconds": min(times),
            "median_wall_seconds": statistics.median(times),
            "mean_wall_seconds": statistics.mean(times),
            "maximum_wall_seconds": max(times),
            "median_tokens_per_second_including_startup": expected_token_count
            / statistics.median(times),
        },
        "failed_repetitions": failed,
        "limitations": [
            "Timing includes process startup, Aiwnios boot, and script setup.",
            "This is a local Aiwnios Windows result, not original TempleOS performance.",
            "No isolated kernel latency, memory peak, or CPU utilization was measured.",
        ],
        "last_log": str(args.log.resolve()),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "summary": report["summary"], "failed_repetitions": failed}, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())

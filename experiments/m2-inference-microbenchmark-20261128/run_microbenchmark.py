#!/usr/bin/env python3
"""Run the isolated Aiwnios TERIModel v1 HolyC microbenchmark."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
RUN = EXP / "run"
EXE = ROOT / "aiwnios" / "worktree" / "Aiwnios-main" / "aiwnios.exe"
REPETITIONS = 3


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()


def capture(pattern: str, log: str) -> list[str]:
    match = re.search(pattern, log, re.MULTILINE)
    if not match:
        raise RuntimeError(f"Required result line missing: {pattern}")
    return list(match.groups())


def main() -> int:
    env = os.environ.copy()
    mingw = ROOT / "toolchain" / "msys64" / "mingw64" / "bin"
    env["PATH"] = str(mingw) + os.pathsep + env.get("PATH", "")
    command = [str(EXE), "-t", RUN.as_posix(), "-c", "InferenceMicrobenchmark.HC"]
    runs = []
    for index in range(1, REPETITIONS + 1):
        result = subprocess.run(
            command,
            cwd=RUN,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )
        log_path = EXP / f"run-{index}.log"
        log_path.write_text(result.stdout, encoding="utf-8", newline="\n")
        if result.returncode != 0 or "MICROBENCH_PASS" not in result.stdout:
            raise RuntimeError(f"Run {index} failed with exit={result.returncode}; see {log_path}")
        timer = capture(r"TIMER_RESOLUTION .*MIN_DELTA=(\d+)_MAX_DELTA=(\d+)_ZERO=(\d+)", result.stdout)
        load = capture(r"LOAD_REPS=(\d+) TOTAL_US=(\d+) MEAN_US=(\d+) SAMPLES_US=(.*)", result.stdout)
        forward = capture(r"FORWARD_REPS=(\d+) CONTEXT=(\d+) TOTAL_US=(\d+) MEAN_US=(\d+) MAX_ABS_DIFF=([^ ]+) CHECKSUM=([^\r\n]+)", result.stdout)
        sample = capture(r"SAMPLE_REPS=(\d+) TOTAL_US=(\d+) MEAN_US=(\d+) TOKEN_SUM=(\d+) FINAL_RNG=(\d+)", result.stdout)
        fixture = capture(r"FIXTURE vocab=(\d+) embed=(\d+) context=(\d+) ff=(\d+) params=(\d+) dtype=(\d+) bytes=(\d+)", result.stdout)
        runs.append({
            "index": index,
            "exit_code": result.returncode,
            "log": str(log_path),
            "log_sha256": sha256(log_path),
            "timer_resolution": {"min_delta_us": int(timer[0]), "max_delta_us": int(timer[1]), "zero_deltas": int(timer[2]), "pairs": 1000},
            "load": {"repetitions": int(load[0]), "total_us": int(load[1]), "mean_us": int(load[2]), "samples_us": [int(x) for x in load[3].split()]},
            "forward": {"repetitions": int(forward[0]), "context_tokens": int(forward[1]), "total_us": int(forward[2]), "mean_us": int(forward[3]), "max_abs_diff_from_warmup": float(forward[4]), "logit_checksum": float(forward[5])},
            "sampling": {"repetitions": int(sample[0]), "total_us": int(sample[1]), "mean_us": int(sample[2]), "token_id_sum": int(sample[3]), "final_rng_state": int(sample[4])},
            "fixture_dimensions": {"vocab": int(fixture[0]), "embed": int(fixture[1]), "context": int(fixture[2]), "ff": int(fixture[3]), "parameters": int(fixture[4]), "dtype": int(fixture[5]), "payload_bytes": int(fixture[6])},
            "sampling_parity": capture(r"SAMPLE_PARITY_OK SEED=(\d+) TOKEN=(\d+)", result.stdout),
            "passed": True,
        })
    zero_counts = [r["timer_resolution"]["zero_deltas"] for r in runs]
    max_deltas = [r["timer_resolution"]["max_delta_us"] for r in runs]
    pair_count = runs[0]["timer_resolution"]["pairs"]
    limitation_text = (
        f"Across {len(runs)} runs, {min(zero_counts)}–{max(zero_counts)} of {pair_count} "
        f"immediate timer pairs were equal per run; the maximum observed delta was "
        f"{max(max_deltas)} us. Timer readings are integer microseconds, so durations "
        "below that granularity cannot be resolved."
    )
    report = {
        "experiment_id": "TERI-M2-AIWNIIOS-MICROBENCHMARK-20261128",
        "repetitions": REPETITIONS,
        "runtime": "Aiwnios on Windows; not original TempleOS",
        "timer": "Aiwnios __GetTicksHP, Windows QueryPerformanceCounter converted to integer microseconds",
        "command": command,
        "working_directory": str(RUN),
        "python": sys.version,
        "platform": platform.platform(),
        "artifacts": {
            str(Path(__file__).resolve()): sha256(Path(__file__).resolve()),
            str(EXE): sha256(EXE),
            str(RUN / "model.teri"): sha256(RUN / "model.teri"),
            str(RUN / "HCRT2.BIN"): sha256(RUN / "HCRT2.BIN"),
            str(RUN / "Registry.HC.Z"): sha256(RUN / "Registry.HC.Z"),
            **{str(p): sha256(p) for p in sorted((RUN / "src").glob("*.HC"))},
            str(RUN / "InferenceMicrobenchmark.HC"): sha256(RUN / "InferenceMicrobenchmark.HC"),
        },
        "runs": runs,
        "limitations": [
            limitation_text,
            "The forward timer includes repeated TLMForwardLast calls, per-call success checks, and loop control; output comparison and checksum work occur after timing.",
            "The sampling timer includes 200 TLMSampleToken calls, per-call success checks, and loop control; token range checks and summation occur after timing. Individual calls were not timed separately.",
            "Forward uses one small synthetic fixture (vocab=128, embed=128, context=64, ff=256), a 12-token input and a single runtime/compiler configuration.",
            "Load timing includes file read, SHA-256 verification, float32-to-float64 conversion, and allocation, but not process startup or Aiwnios boot.",
            "No original TempleOS performance, production-scale model performance, memory peak, or concurrent load was measured.",
        ],
    }
    out = EXP / "report.json"
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "pass", "report": str(out), "runs": [{"timer": r["timer_resolution"], "load_mean_us": r["load"]["mean_us"], "forward_mean_us": r["forward"]["mean_us"], "sampling_mean_us": r["sampling"]["mean_us"], "forward_diff": r["forward"]["max_abs_diff_from_warmup"]} for r in runs]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

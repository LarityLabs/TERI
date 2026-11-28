#!/usr/bin/env python3
"""Verify the saved TERIModel v1 parity, safety, tokenizer, and sampler smokes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments" / "m1-format-smoke"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def check_report(name: str) -> dict:
    return json.loads((EXPERIMENTS / name).read_text(encoding="utf-8"))


def main() -> int:
    reports = {
        "fp32_a": check_report("fp32-a-comparison.json"),
        "fp32_b": check_report("fp32-b-comparison.json"),
        "fp64": check_report("fp64-comparison.json"),
        "dynamic": check_report("dynamic-comparison.json"),
        "fp32_checkpoint": check_report("fp32-checkpoint-verification.json"),
        "fp64_checkpoint": check_report("fp64-checkpoint-verification.json"),
    }
    generation_path = EXPERIMENTS / "aiwnios-generation-final.log"
    rejection_path = EXPERIMENTS / "aiwnios-reject-final.log"
    generation = generation_path.read_text(encoding="utf-8", errors="replace")
    rejection = rejection_path.read_text(encoding="utf-8", errors="replace")
    fp32_log_a = EXPERIMENTS / "aiwnios-fp32-a-final.log"
    fp32_log_b = EXPERIMENTS / "aiwnios-fp32-b-final.log"
    generation_markers = (
        "COLD_RELOAD_OK 0.000000000000000",
        "TOKENIZER_TESTS_OK",
        "CONTEXT_BOUNDARY_OK",
        "SAMPLER_EDGE_CASES_OK",
        "DETERMINISM_OK SEED=77",
        "STOP_CONDITION_OK",
        "GENERATION_SMOKE_PASS",
    )
    rejection_markers = (
        "SAME_SIZE_CORRUPTION_REJECTED",
        "TRUNCATED_FILE_REJECTED",
        "UNKNOWN_VERSION_REJECTED",
        "UNKNOWN_ARCHITECTURE_REJECTED",
        "UNKNOWN_TOKENIZER_REJECTED",
        "RESERVED_BYTE_REJECTED",
        "INVALID_DIMENSION_REJECTED",
        "TOKENIZER_VOCAB_MISMATCH_REJECTED",
        "NONFINITE_WEIGHT_REJECTED",
        "NUMERIC_OVERFLOW_REJECTED",
        "MODEL_REJECTION_SMOKE_PASS",
    )
    exit_codes = {
        name: int((EXPERIMENTS / f"aiwnios-{name}-exit.txt").read_text().strip())
        for name in ("fp32-a", "fp32-b", "fp64", "generation", "dynamic", "reject")
    }
    checks = {
        "fp32_a_parity_pass": reports["fp32_a"]["status"] == "pass",
        "fp32_b_parity_pass": reports["fp32_b"]["status"] == "pass",
        "fp64_parity_pass": reports["fp64"]["status"] == "pass",
        "dynamic_dimension_parity_pass": reports["dynamic"]["status"] == "pass",
        "fp32_checkpoint_payload_verified": reports["fp32_checkpoint"]["status"] == "verified",
        "fp64_checkpoint_payload_verified": reports["fp64_checkpoint"]["status"] == "verified",
        "fp32_repeated_process_logs_identical": sha256(fp32_log_a) == sha256(fp32_log_b),
        "generation_smoke_markers_complete": all(marker in generation for marker in generation_markers),
        "generation_smoke_no_failure_marker": not any(word in generation for word in ("_FAIL", "ACCEPTED")),
        "rejection_smoke_markers_complete": all(marker in rejection for marker in rejection_markers),
        "rejection_smoke_no_failure_marker": not any(word in rejection for word in ("_FAIL", "ACCEPTED")),
        "all_aiwnios_process_exit_codes_zero": all(code == 0 for code in exit_codes.values()),
    }
    input_paths = [
        fp32_log_a,
        fp32_log_b,
        EXPERIMENTS / "aiwnios-fp64-final.log",
        EXPERIMENTS / "aiwnios-dynamic-final.log",
        generation_path,
        rejection_path,
        EXPERIMENTS / "TERRY-v003-fp32.teri",
        EXPERIMENTS / "TERRY-v003-fp64.teri",
        EXPERIMENTS / "dynamic-fixture" / "model.teri",
    ]
    report = {
        "schema_version": 1,
        "status": "pass" if all(checks.values()) else "fail",
        "environment": "Aiwnios on Windows x64; not original TempleOS",
        "checks": checks,
        "process_exit_codes": exit_codes,
        "artifacts": {
            str(path.relative_to(ROOT)): {"bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in input_paths
        },
        "evidence_limits": [
            "Passing these smoke tests does not establish model quality or useful capabilities.",
            "The baseline model still produces whitespace-heavy greedy output.",
            "The tests do not qualify execution inside original TempleOS.",
        ],
    }
    output_path = EXPERIMENTS / "m1-runtime-verification.json"
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

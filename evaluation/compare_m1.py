#!/usr/bin/env python3
"""Compare HolyC TERIModel v1 smoke output with the frozen PyTorch reference."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.teri_model import inspect_model


def compare(log_path: Path, model_path: Path, reference_path: Path, exit_code: int) -> dict:
    log = log_path.read_text(encoding="utf-8", errors="replace")
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    metadata = inspect_model(model_path)

    model_lines = re.findall(
        r"^MODEL_OK (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)$",
        log,
        re.M,
    )
    first_logits = {
        int(index): float(value)
        for index, value in re.findall(r"^FIRST (\d+) (-?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?)$", log, re.M)
    }
    tokens = [int(value) for value in re.findall(r"^TOKEN (\d+)$", log, re.M)]

    expected_model = [
        metadata["vocab_size"],
        metadata["embed_dim"],
        metadata["context_len"],
        metadata["ff_dim"],
        metadata["parameter_count"],
        metadata["payload_bytes"],
        metadata["dtype_code"],
        metadata["architecture_code"],
        metadata["tokenizer_code"],
    ]
    actual_model = [int(value) for value in model_lines[0]] if len(model_lines) == 1 else None
    expected_logits = reference["first_logits"]
    ordered_logits = [first_logits[index] for index in sorted(first_logits)]
    differences = [abs(actual - expected) for actual, expected in zip(ordered_logits, expected_logits)]
    max_absolute_error = max(differences, default=None)
    max_relative_error = max(
        (difference / abs(expected) if expected else difference
         for difference, expected in zip(differences, expected_logits)),
        default=None,
    )
    expected_tokens = reference["tokens"]
    checks = {
        "model_container_integrity": metadata["integrity"] == "verified",
        "runtime_process_exit_code_zero": exit_code == 0,
        "runtime_did_not_reject_model": "MODEL_REJECT" not in log,
        "runtime_model_metadata_matches_file": actual_model == expected_model,
        "runtime_logit_indices_complete": sorted(first_logits) == list(range(len(expected_logits))),
        "runtime_logits_finite": all(math.isfinite(value) for value in ordered_logits),
        "runtime_logits_within_tolerance": max_absolute_error is not None and all(
            difference <= 5e-6 + 1e-6 * abs(expected)
            for difference, expected in zip(differences, expected_logits)
        ),
        "runtime_token_count_matches": len(tokens) == len(expected_tokens),
        "runtime_token_ids_match": tokens == expected_tokens,
    }
    return {
        "schema_version": 1,
        "status": "pass" if all(checks.values()) else "fail",
        "checks": checks,
        "comparison": {
            "dtype": metadata["dtype"],
            "model_file_sha256": metadata["file_sha256"],
            "actual_logit_count": len(first_logits),
            "expected_logit_count": len(expected_logits),
            "max_absolute_logit_error": max_absolute_error,
            "max_relative_logit_error": max_relative_error,
            "absolute_tolerance": 5e-6,
            "relative_tolerance": 1e-6,
            "actual_token_count": len(tokens),
            "expected_token_count": len(expected_tokens),
            "matching_token_count": sum(a == b for a, b in zip(tokens, expected_tokens)),
        },
        "inputs": {
            "log": str(log_path.resolve()),
            "log_sha256": hashlib.sha256(log_path.read_bytes()).hexdigest().upper(),
            "model": str(model_path.resolve()),
            "reference": str(reference_path.resolve()),
            "reference_sha256": hashlib.sha256(reference_path.read_bytes()).hexdigest().upper(),
            "runtime_exit_code": exit_code,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--reference", type=Path, default=Path("baseline/TERRY-v003/reference.json"))
    parser.add_argument("--exit-code", type=int, default=0)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = compare(args.log, args.model, args.reference, args.exit_code)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

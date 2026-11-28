#!/usr/bin/env python3
"""Compare the archived TERRY v0.0.3 Python reference with an Aiwnios log.

Example:
  python compare_m0.py \
    --expected-metadata evaluation/m0_expected_metadata.json \
    --reference baseline/TERRY-v003/reference.json \
    --checkpoint baseline/TERRY-v003/checkpoint.pt \
    --weights baseline/TERRY-v003/terry.bin \
    --actual-log experiments/m0-reproduction/aiwnios-run.log \
    --output experiments/m0-reproduction/m0-comparison.json

PyTorch is used only to read checkpoint metadata with weights_only=True.
The comparison checks a supplied output capture. It cannot authenticate which
program produced the capture or prove the digest of bytes read by the runtime.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


FLOAT_PATTERN = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
LOGIT_LINE = re.compile(rf"^\s*FIRST\s+(\d+)\s+({FLOAT_PATTERN})\s*$", re.MULTILINE)
TOKEN_LINE = re.compile(r"^\s*TOKEN\s+(-?\d+)\s*$", re.MULTILINE)
WEIGHT_OK_LINE = re.compile(r"^\s*WEIGHT_OK\s+(\d+)\s*$", re.MULTILINE)
WEIGHT_REJECT_LINE = re.compile(r"^\s*WEIGHT_REJECT\s*$", re.MULTILINE)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def file_metadata(path: Path) -> dict[str, Any]:
    return {
        "path": str(path.resolve()),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def load_json_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def inspect_checkpoint(path: Path) -> dict[str, Any]:
    try:
        import torch
    except ImportError as error:
        raise RuntimeError("PyTorch is required to inspect checkpoint metadata") from error

    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(checkpoint, dict):
        raise ValueError("Checkpoint root is not a mapping")

    state = checkpoint.get("model")
    if not isinstance(state, dict):
        raise ValueError("Checkpoint has no model state mapping")

    tensor_shapes: dict[str, list[int]] = {}
    parameter_count = 0
    for name, tensor in state.items():
        shape = getattr(tensor, "shape", None)
        numel = getattr(tensor, "numel", None)
        if shape is None or not callable(numel):
            raise ValueError(f"Model entry {name!r} is not a tensor")
        tensor_shapes[str(name)] = [int(size) for size in shape]
        parameter_count += int(numel())

    required_shapes = {
        "e": [128, 128],
        "pos": [64, 128],
        "q.weight": [128, 128],
        "k.weight": [128, 128],
        "v.weight": [128, 128],
        "o.weight": [128, 128],
        "f.weight": [256, 128],
        "f.bias": [256],
        "g.weight": [128, 256],
        "g.bias": [128],
        "out.weight": [128, 128],
        "out.bias": [128],
    }
    dimensions = {
        "vocabulary_size": tensor_shapes.get("e", [None])[0],
        "embedding_size": tensor_shapes.get("e", [None, None])[1],
        "context_length": tensor_shapes.get("pos", [None])[0],
        "feed_forward_size": tensor_shapes.get("f.bias", [None])[0],
    }
    return {
        "step": checkpoint.get("step"),
        "parameter_count": parameter_count,
        "tensor_shapes": tensor_shapes,
        "expected_v0_0_3_shapes_match": tensor_shapes == required_shapes,
        "derived_dimensions": dimensions,
    }


def parse_runtime_log(text: str) -> dict[str, Any]:
    logits: dict[int, float] = {}
    duplicate_logit_indices: list[int] = []
    for match in LOGIT_LINE.finditer(text):
        index = int(match.group(1))
        value = float(match.group(2))
        if index in logits:
            duplicate_logit_indices.append(index)
        logits[index] = value

    weight_ok_sizes = [int(match.group(1)) for match in WEIGHT_OK_LINE.finditer(text)]
    tokens = [int(match.group(1)) for match in TOKEN_LINE.finditer(text)]
    diagnostics = [
        line.strip()
        for line in text.splitlines()
        if "ERROR:" in line or "WARNING" in line
    ]
    return {
        "logits_by_index": logits,
        "duplicate_logit_indices": duplicate_logit_indices,
        "tokens": tokens,
        "weight_ok_sizes": weight_ok_sizes,
        "weight_rejected": bool(WEIGHT_REJECT_LINE.search(text)),
        "diagnostics": diagnostics,
    }


def first_token_mismatch(expected: list[int], actual: list[int]) -> dict[str, Any] | None:
    for index, (expected_id, actual_id) in enumerate(zip(expected, actual)):
        if expected_id != actual_id:
            return {"index": index, "expected": expected_id, "actual": actual_id}
    if len(expected) != len(actual):
        return {
            "index": min(len(expected), len(actual)),
            "expected_length": len(expected),
            "actual_length": len(actual),
            "kind": "length_mismatch",
        }
    return None


def compare(args: argparse.Namespace) -> dict[str, Any]:
    expected_path = Path(args.expected_metadata)
    reference_path = Path(args.reference)
    checkpoint_path = Path(args.checkpoint)
    weights_path = Path(args.weights)
    actual_log_path = Path(args.actual_log)

    for path in (expected_path, reference_path, checkpoint_path, weights_path, actual_log_path):
        if not path.is_file():
            raise FileNotFoundError(f"Input file does not exist: {path}")

    expected = load_json_object(expected_path)
    reference = load_json_object(reference_path)
    if expected.get("schema_version") != 1:
        raise ValueError("Unsupported expected metadata schema_version")

    expected_checkpoint = expected["checkpoint"]
    expected_weights = expected["weights"]
    expected_reference = expected["reference"]
    expected_runtime = expected["runtime_output"]

    checkpoint_file = file_metadata(checkpoint_path)
    weights_file = file_metadata(weights_path)
    reference_file = file_metadata(reference_path)
    actual_log_bytes = actual_log_path.read_bytes()
    actual_log_text = actual_log_bytes.decode("utf-8", errors="replace")
    actual_log_metadata = {
        "path": str(actual_log_path.resolve()),
        "size_bytes": len(actual_log_bytes),
        "sha256": hashlib.sha256(actual_log_bytes).hexdigest().upper(),
    }
    expected_metadata_file = file_metadata(expected_path)

    checkpoint_details = inspect_checkpoint(checkpoint_path)
    parsed = parse_runtime_log(actual_log_text)

    seed = reference.get("seed")
    expected_tokens = reference.get("tokens")
    expected_logits = reference.get("first_logits")
    if not isinstance(seed, str):
        raise ValueError("Reference seed must be a string")
    if not isinstance(expected_tokens, list) or not all(
        isinstance(token, int) and not isinstance(token, bool) for token in expected_tokens
    ):
        raise ValueError("Reference tokens must be an array of integer token IDs")
    if not isinstance(expected_logits, list) or not all(
        isinstance(value, (int, float)) and not isinstance(value, bool) for value in expected_logits
    ):
        raise ValueError("Reference first_logits must be an array of numbers")
    if not all(math.isfinite(float(value)) for value in expected_logits):
        raise ValueError("Reference logits contain a non-finite value")

    try:
        expected_text = (seed.encode("ascii") + bytes(expected_tokens)).decode("ascii")
    except (UnicodeEncodeError, ValueError) as error:
        raise ValueError("Reference seed or token IDs are outside the expected ASCII vocabulary") from error

    vocabulary_size = int(expected_reference["vocabulary_size"])
    expected_token_count = int(expected_reference["token_count"])
    expected_logit_count = int(expected_runtime["logit_count"])
    observed_logits = parsed["logits_by_index"]
    ordered_actual_logits = [observed_logits[index] for index in sorted(observed_logits)]
    logit_indices_complete = list(sorted(observed_logits)) == list(range(expected_logit_count))
    logits_finite = all(math.isfinite(value) for value in ordered_actual_logits)

    max_absolute_error: float | None = None
    max_relative_error: float | None = None
    logits_within_tolerance = False
    if logit_indices_complete and len(expected_logits) == expected_logit_count and logits_finite:
        absolute_errors = [
            abs(ordered_actual_logits[index] - float(expected_logits[index]))
            for index in range(expected_logit_count)
        ]
        relative_errors = [
            absolute_errors[index] / max(abs(float(expected_logits[index])), 1e-12)
            for index in range(expected_logit_count)
        ]
        max_absolute_error = max(absolute_errors, default=0.0)
        max_relative_error = max(relative_errors, default=0.0)
        logits_within_tolerance = all(
            absolute_errors[index]
            <= args.atol + args.rtol * abs(float(expected_logits[index]))
            for index in range(expected_logit_count)
        )

    token_mismatch = first_token_mismatch(expected_tokens, parsed["tokens"])
    reference_text_matches = reference.get("text") == expected_text
    token_ids_in_vocabulary = all(0 <= token < vocabulary_size for token in expected_tokens)
    actual_tokens_in_vocabulary = all(0 <= token < vocabulary_size for token in parsed["tokens"])

    checks: dict[str, bool | None] = {
        "checkpoint_sha256_matches": checkpoint_file["sha256"] == expected_checkpoint["sha256"].upper(),
        "checkpoint_size_matches": checkpoint_file["size_bytes"] == expected_checkpoint["size_bytes"],
        "checkpoint_step_matches": checkpoint_details["step"] == expected_checkpoint["step"],
        "checkpoint_parameter_count_matches": checkpoint_details["parameter_count"]
        == expected_checkpoint["parameter_count"],
        "checkpoint_tensor_shapes_match": checkpoint_details["tensor_shapes"]
        == expected_checkpoint["tensor_shapes"],
        "checkpoint_v0_0_3_shapes_match": checkpoint_details["expected_v0_0_3_shapes_match"],
        "checkpoint_dimensions_match": checkpoint_details["derived_dimensions"]
        == expected_checkpoint["dimensions"],
        "weights_sha256_matches": weights_file["sha256"] == expected_weights["sha256"].upper(),
        "weights_size_matches": weights_file["size_bytes"] == expected_weights["size_bytes"],
        "weight_size_matches_parameter_metadata": weights_file["size_bytes"]
        == expected_weights["parameter_count"] * expected_weights["bytes_per_parameter"],
        "reference_sha256_matches": reference_file["sha256"] == expected_reference["sha256"].upper(),
        "reference_token_count_matches": len(expected_tokens) == expected_token_count,
        "reference_logit_count_matches": len(expected_logits) == expected_logit_count,
        "reference_token_ids_in_vocabulary": token_ids_in_vocabulary,
        "reference_text_matches_seed_and_tokens": reference_text_matches,
        "runtime_weight_ok_marker_present_once": len(parsed["weight_ok_sizes"]) == 1,
        "runtime_did_not_reject_weights": not parsed["weight_rejected"],
        "runtime_reported_weight_bytes_match": parsed["weight_ok_sizes"]
        == [expected_runtime["weight_bytes"]],
        "runtime_logit_indices_complete": logit_indices_complete
        and not parsed["duplicate_logit_indices"],
        "runtime_logits_finite": logits_finite,
        "runtime_logit_count_matches": len(observed_logits) == expected_logit_count,
        "runtime_logits_within_tolerance": logits_within_tolerance,
        "runtime_token_count_matches": len(parsed["tokens"]) == expected_token_count,
        "runtime_token_ids_in_vocabulary": actual_tokens_in_vocabulary,
        "runtime_token_ids_match": token_mismatch is None,
        "runtime_process_exit_code_zero": None
        if args.process_exit_code is None
        else args.process_exit_code == 0,
    }
    failed_checks = [name for name, passed in checks.items() if passed is False]

    return {
        "schema_version": 1,
        "status": "pass" if not failed_checks else "fail",
        "failed_checks": failed_checks,
        "checks": checks,
        "inputs": {
            "expected_metadata": expected_metadata_file,
            "reference": reference_file,
            "checkpoint": checkpoint_file,
            "weights": weights_file,
            "actual_log": actual_log_metadata,
            "process_exit_code": args.process_exit_code,
        },
        "checkpoint_metadata": checkpoint_details,
        "weight_metadata": {
            **weights_file,
            "expected_parameter_count": expected_weights["parameter_count"],
            "bytes_per_parameter": expected_weights["bytes_per_parameter"],
            "encoding": expected_weights["encoding"],
            "runtime_content_digest_attested": False,
            "runtime_reported_loaded_bytes": parsed["weight_ok_sizes"],
        },
        "comparison": {
            "expected_token_count": expected_token_count,
            "actual_token_count": len(parsed["tokens"]),
            "matching_token_count": sum(
                expected_id == actual_id
                for expected_id, actual_id in zip(expected_tokens, parsed["tokens"])
            ),
            "first_token_mismatch": token_mismatch,
            "expected_logit_count": expected_logit_count,
            "actual_logit_count": len(observed_logits),
            "max_absolute_logit_error": max_absolute_error,
            "max_relative_logit_error": max_relative_error,
            "absolute_tolerance": args.atol,
            "relative_tolerance": args.rtol,
            "reference_generated_text_is_self_consistent": reference_text_matches,
            "duplicate_runtime_logit_indices": parsed["duplicate_logit_indices"],
        },
        "runtime_diagnostics": parsed["diagnostics"],
        "evidence_limits": [
            "This report compares the supplied text capture and files. It does not authenticate which program produced the capture.",
            "The current HolyC output reports loaded weight byte count but no digest. Matching the local weight hash and the runtime byte count does not prove the runtime read those exact bytes.",
            "A successful comparison does not establish original TempleOS compatibility or model quality.",
        ],
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-metadata", required=True, help="Frozen expected M0 artifact metadata JSON")
    parser.add_argument("--reference", required=True, help="Python reference.json")
    parser.add_argument("--checkpoint", required=True, help="Checkpoint file to identify and inspect")
    parser.add_argument("--weights", required=True, help="FP64 little-endian weight binary")
    parser.add_argument("--actual-log", required=True, help="Captured Aiwnios stdout/stderr text")
    parser.add_argument("--atol", type=float, default=5e-6, help="Absolute logit tolerance (default: 5e-6)")
    parser.add_argument("--rtol", type=float, default=1e-6, help="Relative logit tolerance (default: 1e-6)")
    parser.add_argument("--process-exit-code", type=int, help="Aiwnios process exit code, if recorded")
    parser.add_argument("--output", default="-", help="Write JSON here, or '-' for stdout (default)")
    args = parser.parse_args(argv)
    if args.atol < 0 or args.rtol < 0:
        parser.error("--atol and --rtol must be non-negative")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        report = compare(args)
        exit_code = 0 if report["status"] == "pass" else 1
    except Exception as error:
        report = {
            "schema_version": 1,
            "status": "error",
            "error": {"type": type(error).__name__, "message": str(error)},
        }
        exit_code = 2

    serialized = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.output == "-":
        sys.stdout.write(serialized)
    else:
        Path(args.output).write_text(serialized, encoding="utf-8", newline="\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
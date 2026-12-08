#!/usr/bin/env python3
"""Deterministic synthetic structured-operator screen; not a model benchmark."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import platform
import statistics
import sys
import time
import zipfile
from pathlib import Path

# Keep the BLAS-backed dense control and direct kernels single-threaded.
for _name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np


N = 128
BATCH = 64
SEEDS = (20261203, 20261204, 20261205, 20261206, 20261207)
REPEATS = 15
ENCODE_REPEATS = 3
DECODE_REPEATS = 5
TOLERANCE = 5.0e-4
FAMILIES = (
    "dense_control",
    "repeated_row",
    "repeated_column",
    "block_diagonal",
    "low_rank",
    "kronecker",
    "circulant",
    "diagonal_plus_low_rank",
    "sparse_10pct",
    "weighted_column_dictionary",
    "shared_block_dictionary",
)


def f32(rng: np.random.Generator, shape: tuple[int, ...]) -> np.ndarray:
    return rng.standard_normal(shape).astype(np.float32)


def build(family: str, seed: int) -> tuple[dict[str, np.ndarray], np.ndarray, int]:
    rng = np.random.default_rng(seed)
    workspace_bytes = 0

    if family == "dense_control":
        rep = {"W": f32(rng, (N, N))}
        W = rep["W"]
        workspace_bytes = N * BATCH * 4
    elif family == "repeated_row":
        rep = {"rows": f32(rng, (16, N)), "row_ids": rng.integers(0, 16, N, dtype=np.uint8)}
        W = rep["rows"][rep["row_ids"]]
        workspace_bytes = 16 * BATCH * 4
    elif family == "repeated_column":
        rep = {"columns": f32(rng, (N, 16)), "column_ids": rng.integers(0, 16, N, dtype=np.uint8)}
        W = rep["columns"][:, rep["column_ids"]]
        workspace_bytes = 16 * BATCH * 4
    elif family == "block_diagonal":
        rep = {"blocks": f32(rng, (16, 8, 8))}
        W = np.zeros((N, N), dtype=np.float32)
        for i, block in enumerate(rep["blocks"]):
            W[i * 8 : (i + 1) * 8, i * 8 : (i + 1) * 8] = block
        workspace_bytes = N * BATCH * 4
    elif family == "low_rank":
        rep = {"U": f32(rng, (N, 16)), "V": f32(rng, (16, N))}
        W = rep["U"] @ rep["V"]
        workspace_bytes = 16 * BATCH * 4
    elif family == "kronecker":
        rep = {"A": f32(rng, (16, 16)), "B": f32(rng, (8, 8))}
        W = np.kron(rep["A"], rep["B"])
        workspace_bytes = N * BATCH * 4
    elif family == "circulant":
        rep = {"first_column": f32(rng, (N,))}
        idx = (np.arange(N)[:, None] - np.arange(N)[None, :]) % N
        W = rep["first_column"][idx]
        workspace_bytes = 2 * N * BATCH * 8
    elif family == "diagonal_plus_low_rank":
        rep = {
            "diagonal": f32(rng, (N,)),
            "U": f32(rng, (N, 8)),
            "V": f32(rng, (8, N)),
        }
        W = np.diag(rep["diagonal"]) + rep["U"] @ rep["V"]
        workspace_bytes = 8 * BATCH * 4
    elif family == "sparse_10pct":
        per_row = round(N * 0.10)
        cols = np.stack([rng.choice(N, per_row, replace=False) for _ in range(N)]).astype(np.uint8)
        rows = np.repeat(np.arange(N, dtype=np.uint8), per_row)
        flat_cols = cols.reshape(-1)
        values = f32(rng, (N * per_row,))
        rep = {"rows": rows, "cols": flat_cols, "values": values}
        W = np.zeros((N, N), dtype=np.float32)
        W[rows, flat_cols] = values
        workspace_bytes = len(values) * BATCH * 4
    elif family == "weighted_column_dictionary":
        rep = {
            "dictionary": f32(rng, (N, 16)),
            "column_ids": rng.integers(0, 16, N, dtype=np.uint8),
            "scales": f32(rng, (N,)),
        }
        W = rep["dictionary"][:, rep["column_ids"]] * rep["scales"][None, :]
        workspace_bytes = 16 * BATCH * 4
    elif family == "shared_block_dictionary":
        rep = {
            "block_dictionary": f32(rng, (4, 8, 8)),
            "block_ids": rng.integers(0, 4, 16, dtype=np.uint8),
        }
        W = np.zeros((N, N), dtype=np.float32)
        for i, block_id in enumerate(rep["block_ids"]):
            W[i * 8 : (i + 1) * 8, i * 8 : (i + 1) * 8] = rep["block_dictionary"][block_id]
        workspace_bytes = N * BATCH * 4
    else:
        raise ValueError(f"unsupported family: {family}")

    return rep, np.asarray(W, dtype=np.float32), workspace_bytes


def direct(family: str, rep: dict[str, np.ndarray], X: np.ndarray) -> np.ndarray:
    if family == "dense_control":
        return rep["W"] @ X
    if family == "repeated_row":
        return (rep["rows"] @ X)[rep["row_ids"]]
    if family == "repeated_column":
        grouped = np.zeros((16, X.shape[1]), dtype=np.float32)
        for col, group in enumerate(rep["column_ids"]):
            grouped[group] += X[col]
        return rep["columns"] @ grouped
    if family == "block_diagonal":
        xb = X.reshape(16, 8, X.shape[1])
        return np.einsum("bij,bjk->bik", rep["blocks"], xb, optimize=True).reshape(N, X.shape[1])
    if family == "low_rank":
        return rep["U"] @ (rep["V"] @ X)
    if family == "kronecker":
        x3 = X.reshape(16, 8, X.shape[1])
        return np.einsum("ij,kl,jlb->ikb", rep["A"], rep["B"], x3, optimize=True).reshape(N, X.shape[1])
    if family == "circulant":
        spectrum = np.fft.fft(rep["first_column"])[:, None]
        return np.fft.ifft(spectrum * np.fft.fft(X, axis=0), axis=0).real.astype(np.float32)
    if family == "diagonal_plus_low_rank":
        return rep["diagonal"][:, None] * X + rep["U"] @ (rep["V"] @ X)
    if family == "sparse_10pct":
        result = np.zeros((N, X.shape[1]), dtype=np.float32)
        np.add.at(result, rep["rows"], rep["values"][:, None] * X[rep["cols"]])
        return result
    if family == "weighted_column_dictionary":
        grouped = np.zeros((16, X.shape[1]), dtype=np.float32)
        for col, group in enumerate(rep["column_ids"]):
            grouped[group] += rep["scales"][col] * X[col]
        return rep["dictionary"] @ grouped
    if family == "shared_block_dictionary":
        xb = X.reshape(16, 8, X.shape[1])
        selected = rep["block_dictionary"][rep["block_ids"]]
        return np.einsum("bij,bjk->bik", selected, xb, optimize=True).reshape(N, X.shape[1])
    raise ValueError(f"unsupported family: {family}")


def encode(rep: dict[str, np.ndarray], family: str) -> bytes:
    buf = io.BytesIO()
    payload = dict(rep)
    payload["metadata_json"] = np.asarray(json.dumps({"family": family, "matrix_shape": [N, N], "dtype": "float32"}))
    np.savez_compressed(buf, **payload)
    return buf.getvalue()


def decode(blob: bytes) -> dict[str, np.ndarray]:
    with np.load(io.BytesIO(blob), allow_pickle=False) as z:
        return {key: z[key] for key in z.files if key != "metadata_json"}


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - t0) / 1_000_000)
    return statistics.median(samples)


def run_one(family: str, seed: int) -> dict[str, object]:
    rep, W, workspace_bytes = build(family, seed)
    rng = np.random.default_rng(seed ^ 0x5A17)
    X = f32(rng, (N, BATCH))
    dense_result = W @ X

    blob = encode(rep, family)
    decoded = decode(blob)
    direct_result = direct(family, decoded, X)
    delta = np.abs(dense_result - direct_result)
    max_abs = float(delta.max(initial=0.0))
    reference_norm = float(np.linalg.norm(dense_result))
    relative_l2 = float(np.linalg.norm(delta) / max(reference_norm, 1e-30))

    if max_abs > TOLERANCE:
        raise RuntimeError(f"{family} seed={seed} mismatch: max_abs={max_abs}")

    encode_ms = median_ms(lambda: encode(rep, family), ENCODE_REPEATS)
    decode_ms = median_ms(lambda: decode(blob), DECODE_REPEATS)
    dense_ms = median_ms(lambda: W @ X, REPEATS)
    direct_ms = median_ms(lambda: direct(family, decoded, X), REPEATS)

    raw_rep_bytes = sum(int(a.nbytes) for a in rep.values())
    estimated_peak_numpy_bytes = (
        2 * raw_rep_bytes
        + int(W.nbytes)
        + int(X.nbytes)
        + 2 * int(dense_result.nbytes)
        + int(workspace_bytes)
    )
    return {
        "configuration_id": f"{family}-seed{seed}",
        "family": family,
        "seed": seed,
        "matrix_shape": f"{N}x{N}",
        "batch_vectors": BATCH,
        "dtype": "float32",
        "representation_array_bytes": raw_rep_bytes,
        "dense_matrix_bytes": int(W.nbytes),
        "serialized_npz_bytes": len(blob),
        "serialized_sha256": hashlib.sha256(blob).hexdigest().upper(),
        "dense_to_serialized_ratio": float(W.nbytes / max(len(blob), 1)),
        "encode_median_ms": encode_ms,
        "decode_median_ms": decode_ms,
        "dense_matmul_median_ms": dense_ms,
        "direct_operator_median_ms": direct_ms,
        "direct_over_dense_speed_ratio": float(dense_ms / max(direct_ms, 1e-12)),
        "max_abs_output_delta": max_abs,
        "relative_l2_output_delta": relative_l2,
        "numerical_check": "pass",
        "estimated_peak_numpy_array_bytes": estimated_peak_numpy_bytes,
        "memory_note": "Tracked representation, dense reference, input/output, and declared workspace arrays; excludes Python/NumPy runtime and allocator overhead.",
    }


def write_report(out: Path, records: list[dict[str, object]], code_sha: str) -> None:
    lines = [
        "# Compressed-domain operator screen v1",
        "",
        "**Date:** 2026-12-03  ",
        "**Scope:** 11 synthetic matrix-representation families × 5 deterministic seeds = 55 controlled operator configurations.",
        "**Command:** `.venv\\Scripts\\python.exe experiments\\compressed-operator-screen-v1-2026-12-03\\run_operator_screen.py`",
        f"**Script SHA-256:** `{code_sha}`",
        f"**Runtime:** Python {platform.python_version()}, NumPy {np.__version__}, {platform.platform()}, logical CPUs reported: {os.cpu_count()}.",
        "",
        "## Method",
        "",
        f"Each case constructs a deterministic `{N}×{N}` float32 operator from its named representation, serializes the representation and metadata as a compressed NPZ container, decodes it, and compares a direct representation-specific operator with a dense float32 matrix reference over {BATCH} input vectors. Encoding, decoding, dense matmul, and direct-operator times are medians of repeated host measurements. BLAS thread environment variables are set to one before NumPy import.",
        "",
        "The 11 families are: " + ", ".join(FAMILIES) + ".",
        "",
        "## Results by family",
        "",
        "| Family | Cases | Median serialized bytes | Median dense/direct ratio | Median max absolute delta | Max estimated live array bytes |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for family in FAMILIES:
        group = [r for r in records if r["family"] == family]
        lines.append(
            f"| {family} | {len(group)} | {statistics.median(int(r['serialized_npz_bytes']) for r in group):.0f} | "
            f"{statistics.median(float(r['direct_over_dense_speed_ratio']) for r in group):.3f}× | "
            f"{max(float(r['max_abs_output_delta']) for r in group):.3g} | "
            f"{max(int(r['estimated_peak_numpy_array_bytes']) for r in group):,} |"
        )
    lines += [
        "",
        "## Interpretation and limits",
        "",
        f"All {len(records)} outputs met the predeclared absolute tolerance `{TOLERANCE:g}` against their own dense matrix constructions. This is numerical/operator evidence only. The matrices were generated from their corresponding structured factors; this does not show that arbitrary dense weights can be compressed losslessly, nor that a trained model retains task quality under a structured parameterization.",
        "",
        "Serialized size is the actual compressed NPZ container size for the stored arrays plus small family metadata. It does not include a production model header, optimizer state, code, tokenizer, or runtime. The memory column is a tracked NumPy-array estimate, not process peak RSS; it excludes Python/NumPy overhead and some transient allocator behavior. Timing is a small host microbenchmark over a batched matrix operation and is not full-model inference, training throughput, TempleOS performance, or a portable speed claim.",
        "",
        "No language-model training, checkpoint loading, dataset reading, final evaluation, native HolyC execution, or candidate promotion occurred in this screen. Direct execution on compressed representations was measured on the host only.",
        "",
        "## Reproduction artifacts",
        "",
        "- `results.json`: complete per-configuration measurements and environment.",
        "- `results.csv`: tabular per-configuration measurements.",
        "- `run_operator_screen.py`: deterministic generator, serializer, reference and direct kernels.",
        "",
    ]
    (out / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    records = [run_one(family, seed) for family in FAMILIES for seed in SEEDS]
    code_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest().upper()
    summary = {
        "schema_version": 1,
        "campaign_id": "TERI-COMPRESSED-OPERATOR-SCREEN-V1-20261203",
        "date": "2026-12-03",
        "status": "completed",
        "script_sha256": code_sha,
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "cpu_count_logical": os.cpu_count(),
        "matrix_shape": [N, N],
        "batch_vectors": BATCH,
        "dtype": "float32",
        "seeds": list(SEEDS),
        "families": list(FAMILIES),
        "configuration_count": len(records),
        "repeats": {"operator_median": REPEATS, "encode_median": ENCODE_REPEATS, "decode_median": DECODE_REPEATS},
        "absolute_tolerance": TOLERANCE,
        "all_numerical_checks_pass": all(r["numerical_check"] == "pass" for r in records),
        "source_data_read": False,
        "checkpoint_read": False,
        "final_eval_read": False,
        "training_run": False,
        "records": records,
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (out / "results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    write_report(out, records, code_sha)
    print(json.dumps({"campaign_id": summary["campaign_id"], "configurations": len(records), "all_checks_pass": summary["all_numerical_checks_pass"], "script_sha256": code_sha}, sort_keys=True))
    return 0 if summary["all_numerical_checks_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

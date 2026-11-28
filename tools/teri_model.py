#!/usr/bin/env python3
"""Pack and verify TERIModel v1 files from trusted PyTorch checkpoints."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any


MAGIC = b"TERI\r\n\x1a\n"
VERSION = 1
HEADER_SIZE = 80
HEADER = struct.Struct("<8sHHBBBBIIIIQQ32s")
ARCHITECTURE_TRANSFORMER_V1 = 1
TOKENIZER_UNSPECIFIED = 0
TOKENIZER_ASCII128_REPLACEMENT_V1 = 1
ARCHITECTURES = {
    ARCHITECTURE_TRANSFORMER_V1: "single-layer-single-head-decoder-transformer-v1",
}
TOKENIZERS = {
    TOKENIZER_UNSPECIFIED: "unspecified-external-tokenizer",
    TOKENIZER_ASCII128_REPLACEMENT_V1: "ascii128-nonascii-to-question-mark-v1",
}
MAX_U32 = (1 << 32) - 1
MAX_U64 = (1 << 64) - 1
TENSOR_ORDER = (
    "e",
    "pos",
    "q.weight",
    "k.weight",
    "v.weight",
    "o.weight",
    "f.weight",
    "f.bias",
    "g.weight",
    "g.bias",
    "out.weight",
    "out.bias",
)
DTYPES = {
    "fp32": {
        "code": 1,
        "size": 4,
        "name": "IEEE-754 binary32 little-endian",
        "numpy": "<f4",
    },
    "fp64": {
        "code": 2,
        "size": 8,
        "name": "IEEE-754 binary64 little-endian",
        "numpy": "<f8",
    },
}
DTYPES_BY_CODE = {spec["code"]: (name, spec) for name, spec in DTYPES.items()}


class ModelFormatError(ValueError):
    """Raised when a checkpoint or TERIModel file violates the format."""


def parameter_count(vocab_size: int, embed_dim: int, context_len: int, ff_dim: int) -> int:
    """Return the v1 transformer parameter count for the specified dimensions."""
    dimensions = (vocab_size, embed_dim, context_len, ff_dim)
    if any(not isinstance(value, int) or isinstance(value, bool) for value in dimensions):
        raise ModelFormatError("Model dimensions must be integers")
    if any(value <= 0 or value > MAX_U32 for value in dimensions):
        raise ModelFormatError("Model dimensions must be positive u32 values")

    count = (
        2 * vocab_size * embed_dim
        + context_len * embed_dim
        + 4 * embed_dim * embed_dim
        + 2 * embed_dim * ff_dim
        + ff_dim
        + embed_dim
        + vocab_size
    )
    if count > MAX_U64:
        raise ModelFormatError("Parameter count exceeds the u64 header field")
    return count


def validate_tokenizer(vocab_size: int, tokenizer_code: int) -> None:
    """Check the vocabulary constraints implied by a tokenizer identifier."""
    if tokenizer_code not in TOKENIZERS:
        raise ModelFormatError(f"Unsupported tokenizer code {tokenizer_code!r}")
    if tokenizer_code == TOKENIZER_ASCII128_REPLACEMENT_V1 and vocab_size != 128:
        raise ModelFormatError("Tokenizer code 1 requires a 128-token vocabulary")


def _torch_module() -> Any:
    try:
        import torch
    except ImportError as error:
        raise RuntimeError("PyTorch is required for checkpoint packing and comparison") from error
    return torch


def load_checkpoint_model(checkpoint_path: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, int]]:
    """Read tensor state from a trusted PyTorch checkpoint in restricted mode."""
    torch = _torch_module()
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if not isinstance(checkpoint, dict):
        raise ModelFormatError("Checkpoint root must be a mapping")

    state = checkpoint.get("model")
    if not isinstance(state, dict):
        raise ModelFormatError("Checkpoint must contain a 'model' state mapping")
    if set(state) != set(TENSOR_ORDER):
        missing = sorted(set(TENSOR_ORDER) - set(state))
        extra = sorted(set(state) - set(TENSOR_ORDER))
        raise ModelFormatError(f"Unexpected checkpoint tensors, missing={missing}, extra={extra}")

    embeddings = state["e"]
    positions = state["pos"]
    feed_forward_bias = state["f.bias"]
    if not isinstance(embeddings, torch.Tensor) or embeddings.ndim != 2:
        raise ModelFormatError("Tensor 'e' must be a rank-2 tensor")
    if not isinstance(positions, torch.Tensor) or positions.ndim != 2:
        raise ModelFormatError("Tensor 'pos' must be a rank-2 tensor")
    if not isinstance(feed_forward_bias, torch.Tensor) or feed_forward_bias.ndim != 1:
        raise ModelFormatError("Tensor 'f.bias' must be a rank-1 tensor")

    vocab_size, embed_dim = (int(size) for size in embeddings.shape)
    context_len, position_embed_dim = (int(size) for size in positions.shape)
    ff_dim = int(feed_forward_bias.shape[0])
    dimensions = {
        "vocab_size": vocab_size,
        "embed_dim": embed_dim,
        "context_len": context_len,
        "ff_dim": ff_dim,
    }
    formula_count = parameter_count(vocab_size, embed_dim, context_len, ff_dim)
    expected_shapes = {
        "e": (vocab_size, embed_dim),
        "pos": (context_len, embed_dim),
        "q.weight": (embed_dim, embed_dim),
        "k.weight": (embed_dim, embed_dim),
        "v.weight": (embed_dim, embed_dim),
        "o.weight": (embed_dim, embed_dim),
        "f.weight": (ff_dim, embed_dim),
        "f.bias": (ff_dim,),
        "g.weight": (embed_dim, ff_dim),
        "g.bias": (embed_dim,),
        "out.weight": (vocab_size, embed_dim),
        "out.bias": (vocab_size,),
    }
    if position_embed_dim != embed_dim:
        raise ModelFormatError("Position embeddings must use the embedding dimension")

    tensor_count = 0
    for name in TENSOR_ORDER:
        tensor = state[name]
        if not isinstance(tensor, torch.Tensor):
            raise ModelFormatError(f"Checkpoint entry {name!r} is not a tensor")
        if not tensor.is_floating_point():
            raise ModelFormatError(f"Checkpoint tensor {name!r} must be floating point")
        if tuple(int(size) for size in tensor.shape) != expected_shapes[name]:
            raise ModelFormatError(
                f"Checkpoint tensor {name!r} has shape {tuple(tensor.shape)}, "
                f"expected {expected_shapes[name]}"
            )
        tensor_count += int(tensor.numel())

    if tensor_count != formula_count:
        raise ModelFormatError(
            f"Tensor parameter count {tensor_count} does not match dimension formula {formula_count}"
        )
    return checkpoint, state, dimensions


def _serialize_payload(state: dict[str, Any], dtype_name: str) -> bytes:
    torch = _torch_module()
    try:
        import numpy as np
    except ImportError as error:
        raise RuntimeError("NumPy is required for explicit little-endian weight encoding") from error

    target_dtype = torch.float32 if dtype_name == "fp32" else torch.float64
    numpy_dtype = np.dtype(DTYPES[dtype_name]["numpy"])
    chunks: list[bytes] = []
    for name in TENSOR_ORDER:
        source = state[name]
        converted = source.detach().to(device="cpu", dtype=target_dtype).contiguous()
        if not bool(torch.isfinite(converted).all().item()):
            raise ModelFormatError(f"Checkpoint tensor {name!r} contains non-finite values")
        array = converted.numpy().astype(numpy_dtype, copy=False)
        chunks.append(array.tobytes(order="C"))
    return b"".join(chunks)


def _make_header(
    dimensions: dict[str, int], dtype_name: str, payload: bytes, tokenizer_code: int
) -> tuple[bytes, dict[str, Any]]:
    dtype = DTYPES[dtype_name]
    expected_parameters = parameter_count(
        dimensions["vocab_size"],
        dimensions["embed_dim"],
        dimensions["context_len"],
        dimensions["ff_dim"],
    )
    expected_payload_size = expected_parameters * dtype["size"]
    if len(payload) != expected_payload_size:
        raise ModelFormatError(
            f"Payload has {len(payload)} bytes, expected {expected_payload_size}"
        )
    if len(payload) > MAX_U64:
        raise ModelFormatError("Payload size exceeds the u64 header field")

    payload_digest = hashlib.sha256(payload).digest()
    header = HEADER.pack(
        MAGIC,
        VERSION,
        HEADER_SIZE,
        dtype["code"],
        ARCHITECTURE_TRANSFORMER_V1,
        tokenizer_code,
        0,
        dimensions["vocab_size"],
        dimensions["embed_dim"],
        dimensions["context_len"],
        dimensions["ff_dim"],
        expected_parameters,
        len(payload),
        payload_digest,
    )
    if len(header) != HEADER_SIZE:
        raise AssertionError("Internal TERIModel header size mismatch")
    metadata = {
        "format": "TERIModel",
        "version": VERSION,
        "header_bytes": HEADER_SIZE,
        "dtype_code": dtype["code"],
        "dtype": dtype_name,
        "dtype_encoding": dtype["name"],
        "architecture_code": ARCHITECTURE_TRANSFORMER_V1,
        "architecture": ARCHITECTURES[ARCHITECTURE_TRANSFORMER_V1],
        "tokenizer_code": tokenizer_code,
        "tokenizer": TOKENIZERS[tokenizer_code],
        "vocab_size": dimensions["vocab_size"],
        "embed_dim": dimensions["embed_dim"],
        "context_len": dimensions["context_len"],
        "ff_dim": dimensions["ff_dim"],
        "parameter_count": expected_parameters,
        "payload_bytes": len(payload),
        "payload_sha256": payload_digest.hex().upper(),
    }
    return header, metadata


def _read_model(path: Path, include_payload: bool = False) -> tuple[dict[str, Any], bytes | None]:
    file_size = path.stat().st_size
    with path.open("rb") as stream:
        header_bytes = stream.read(HEADER_SIZE)
        if len(header_bytes) != HEADER_SIZE:
            raise ModelFormatError(f"File is shorter than the {HEADER_SIZE}-byte header")
        (
            magic,
            version,
            header_size,
            dtype_code,
            architecture_code,
            tokenizer_code,
            reserved,
            vocab_size,
            embed_dim,
            context_len,
            ff_dim,
            recorded_parameters,
            recorded_payload_size,
            recorded_payload_digest,
        ) = HEADER.unpack(header_bytes)

        if magic != MAGIC:
            raise ModelFormatError("Invalid TERIModel magic")
        if version != VERSION:
            raise ModelFormatError(f"Unsupported model version {version}")
        if header_size != HEADER_SIZE:
            raise ModelFormatError(f"Header size is {header_size}, expected {HEADER_SIZE}")
        if architecture_code not in ARCHITECTURES:
            raise ModelFormatError(f"Unsupported architecture code {architecture_code}")
        if tokenizer_code not in TOKENIZERS:
            raise ModelFormatError(f"Unsupported tokenizer code {tokenizer_code}")
        validate_tokenizer(vocab_size, tokenizer_code)
        if reserved != 0:
            raise ModelFormatError("Reserved header byte must be zero")
        if dtype_code not in DTYPES_BY_CODE:
            raise ModelFormatError(f"Unsupported dtype code {dtype_code}")

        dtype_name, dtype = DTYPES_BY_CODE[dtype_code]
        formula_parameters = parameter_count(vocab_size, embed_dim, context_len, ff_dim)
        if recorded_parameters != formula_parameters:
            raise ModelFormatError(
                f"Header parameter count {recorded_parameters} does not match "
                f"dimension formula {formula_parameters}"
            )
        expected_payload_size = formula_parameters * dtype["size"]
        if recorded_payload_size != expected_payload_size:
            raise ModelFormatError(
                f"Header payload size {recorded_payload_size} does not match "
                f"expected {expected_payload_size}"
            )
        expected_file_size = HEADER_SIZE + expected_payload_size
        if file_size != expected_file_size:
            raise ModelFormatError(
                f"File is {file_size} bytes, expected exactly {expected_file_size}"
            )

        payload_digest = hashlib.sha256()
        file_digest = hashlib.sha256(header_bytes)
        payload_chunks: list[bytes] | None = [] if include_payload else None
        remaining = expected_payload_size
        while remaining:
            chunk = stream.read(min(1024 * 1024, remaining))
            if not chunk:
                raise ModelFormatError("Truncated model payload")
            payload_digest.update(chunk)
            file_digest.update(chunk)
            if payload_chunks is not None:
                payload_chunks.append(chunk)
            remaining -= len(chunk)
        if stream.read(1):
            raise ModelFormatError("Trailing bytes after model payload")

    actual_payload_digest = payload_digest.digest()
    if actual_payload_digest != recorded_payload_digest:
        raise ModelFormatError("Payload SHA-256 does not match the header")

    dimensions = {
        "vocab_size": vocab_size,
        "embed_dim": embed_dim,
        "context_len": context_len,
        "ff_dim": ff_dim,
    }
    metadata = {
        "format": "TERIModel",
        "version": version,
        "header_bytes": header_size,
        "dtype_code": dtype_code,
        "dtype": dtype_name,
        "dtype_encoding": dtype["name"],
        "architecture_code": architecture_code,
        "architecture": ARCHITECTURES[architecture_code],
        "tokenizer_code": tokenizer_code,
        "tokenizer": TOKENIZERS[tokenizer_code],
        **dimensions,
        "parameter_count": recorded_parameters,
        "payload_bytes": recorded_payload_size,
        "payload_sha256": actual_payload_digest.hex().upper(),
        "file_bytes": file_size,
        "file_sha256": file_digest.hexdigest().upper(),
        "integrity": "verified",
    }
    payload = b"".join(payload_chunks) if payload_chunks is not None else None
    return metadata, payload


def inspect_model(model_path: str | Path) -> dict[str, Any]:
    """Validate header, dimensions, exact file length, and payload digest."""
    path = Path(model_path)
    metadata, _ = _read_model(path)
    return metadata


def verify_model(
    model_path: str | Path, checkpoint_path: str | Path | None = None
) -> dict[str, Any]:
    """Verify the container, optionally matching its payload to a checkpoint."""
    path = Path(model_path)
    metadata, model_payload = _read_model(path, include_payload=checkpoint_path is not None)
    checks: dict[str, bool] = {"header_and_payload_integrity": True}
    checkpoint_metadata: dict[str, Any] | None = None

    if checkpoint_path is not None:
        loaded_checkpoint, state, dimensions = load_checkpoint_model(Path(checkpoint_path))
        expected_payload = _serialize_payload(state, metadata["dtype"])
        expected_parameters = parameter_count(**dimensions)
        checks["checkpoint_dimensions_match"] = all(
            metadata[name] == dimensions[source_name]
            for name, source_name in (
                ("vocab_size", "vocab_size"),
                ("embed_dim", "embed_dim"),
                ("context_len", "context_len"),
                ("ff_dim", "ff_dim"),
            )
        )
        checks["checkpoint_parameter_count_matches"] = (
            metadata["parameter_count"] == expected_parameters
        )
        checks["checkpoint_payload_matches"] = model_payload == expected_payload
        checkpoint_metadata = {
            "path": str(Path(checkpoint_path).resolve()),
            "step": None,
            "parameter_count": expected_parameters,
            "dimensions": dimensions,
        }
        checkpoint_metadata["step"] = loaded_checkpoint.get("step")

    verified = all(checks.values())
    return {
        "status": "verified" if verified else "failed",
        "model": metadata,
        "checkpoint": checkpoint_metadata,
        "checks": checks,
    }


def _atomic_write_model(
    output_path: str | Path, model_bytes: bytes, overwrite: bool = False
) -> None:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing model file: {destination}")

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(model_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        inspect_model(temporary_path)
        if destination.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite existing model file: {destination}")
        os.replace(temporary_path, destination)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def pack_checkpoint(
    checkpoint_path: str | Path,
    output_path: str | Path,
    dtype_name: str = "fp32",
    tokenizer_code: int = TOKENIZER_UNSPECIFIED,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Pack a trusted Torch checkpoint atomically into TERIModel v1."""
    if dtype_name not in DTYPES:
        raise ModelFormatError(f"Unsupported dtype {dtype_name!r}")
    if tokenizer_code not in TOKENIZERS:
        raise ModelFormatError(f"Unsupported tokenizer code {tokenizer_code!r}")
    _, state, dimensions = load_checkpoint_model(Path(checkpoint_path))
    validate_tokenizer(dimensions["vocab_size"], tokenizer_code)
    payload = _serialize_payload(state, dtype_name)
    header, _ = _make_header(dimensions, dtype_name, payload, tokenizer_code)
    model_bytes = header + payload
    expected_size = HEADER_SIZE + parameter_count(**dimensions) * DTYPES[dtype_name]["size"]
    if len(model_bytes) != expected_size:
        raise ModelFormatError(f"Packed file has {len(model_bytes)} bytes, expected {expected_size}")

    _atomic_write_model(output_path, model_bytes, overwrite=overwrite)
    result = verify_model(output_path, checkpoint_path)
    if result["status"] != "verified":
        raise ModelFormatError("Packed output failed checkpoint verification")
    return result


def _write_json(value: dict[str, Any], output: str) -> None:
    serialized = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if output == "-":
        sys.stdout.write(serialized)
    else:
        Path(output).write_text(serialized, encoding="utf-8", newline="\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    pack_parser = subparsers.add_parser("pack", help="Pack a trusted Torch checkpoint")
    pack_parser.add_argument("--checkpoint", required=True)
    pack_parser.add_argument("--output", required=True)
    pack_parser.add_argument("--dtype", choices=sorted(DTYPES), default="fp32")
    pack_parser.add_argument("--tokenizer-code", choices=(0, 1), type=int, default=0)
    pack_parser.add_argument("--force", action="store_true", help="Atomically replace an existing output")
    pack_parser.add_argument("--json-output", default="-", help="Write command result JSON here, or '-' for stdout")

    inspect_parser = subparsers.add_parser("inspect", help="Validate and print model metadata")
    inspect_parser.add_argument("--model", required=True)
    inspect_parser.add_argument("--json-output", default="-", help="Write command result JSON here, or '-' for stdout")

    verify_parser = subparsers.add_parser("verify", help="Verify a model and optionally compare a checkpoint")
    verify_parser.add_argument("--model", required=True)
    verify_parser.add_argument("--checkpoint", help="Trusted Torch checkpoint for payload comparison")
    verify_parser.add_argument("--json-output", default="-", help="Write command result JSON here, or '-' for stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.command == "pack":
            result = pack_checkpoint(
                args.checkpoint,
                args.output,
                dtype_name=args.dtype,
                tokenizer_code=args.tokenizer_code,
                overwrite=args.force,
            )
            report = {"operation": "pack", **result}
            exit_code = 0
        elif args.command == "inspect":
            report = {"operation": "inspect", "model": inspect_model(args.model)}
            exit_code = 0
        else:
            report = {"operation": "verify", **verify_model(args.model, args.checkpoint)}
            exit_code = 0 if report["status"] == "verified" else 1
    except Exception as error:
        report = {
            "operation": args.command,
            "status": "error",
            "error": {"type": type(error).__name__, "message": str(error)},
        }
        exit_code = 2

    _write_json(report, args.json_output)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

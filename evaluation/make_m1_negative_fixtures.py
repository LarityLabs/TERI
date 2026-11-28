#!/usr/bin/env python3
"""Make local malformed TERIModel files for HolyC rejection tests."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "m1-format-smoke" / "invalid-models"
OUT.mkdir(parents=True, exist_ok=True)

fp32 = (ROOT / "experiments" / "m1-format-smoke" / "TERRY-v003-fp32.teri").read_bytes()
fp64 = (ROOT / "experiments" / "m1-format-smoke" / "TERRY-v003-fp64.teri").read_bytes()

def write(name: str, data: bytes | bytearray) -> None:
    (OUT / name).write_bytes(data)

corrupt = bytearray(fp32)
corrupt[80] ^= 1
write("same-size-corrupt.teri", corrupt)
write("truncated.teri", fp32[:-1])

bad_version = bytearray(fp32)
struct.pack_into("<H", bad_version, 8, 2)
write("bad-version.teri", bad_version)

bad_architecture = bytearray(fp32)
bad_architecture[13] = 2
write("bad-architecture.teri", bad_architecture)

bad_tokenizer = bytearray(fp32)
bad_tokenizer[14] = 2
write("bad-tokenizer.teri", bad_tokenizer)

bad_reserved = bytearray(fp32)
bad_reserved[15] = 1
write("bad-reserved.teri", bad_reserved)

bad_dimensions = bytearray(fp32)
struct.pack_into("<I", bad_dimensions, 16, 0)
write("bad-dimensions.teri", bad_dimensions)

nonfinite = bytearray(fp32)
nonfinite[80:84] = struct.pack("<f", float("inf"))
nonfinite[48:80] = hashlib.sha256(nonfinite[80:]).digest()
write("nonfinite-weight.teri", nonfinite)

overflow = bytearray(fp64)
vocab, embed, context, ff = struct.unpack_from("<IIII", overflow, 16)
assert (vocab, embed, context, ff) == (128, 128, 64, 256)
e_offset = 80
q_offset = e_offset + vocab * embed * 8 + context * embed * 8
k_offset = q_offset + embed * embed * 8
struct.pack_into("<d", overflow, e_offset + 10 * embed * 8, 1e100)
for matrix_offset in (q_offset, k_offset):
    for i in range(embed):
        struct.pack_into("<d", overflow, matrix_offset + i * 8, 1e100)
overflow[48:80] = hashlib.sha256(overflow[80:]).digest()
write("overflowing-attention.teri", overflow)

dynamic = bytearray((OUT.parent / "dynamic-fixture" / "model.teri").read_bytes())
dynamic[14] = 1
write("tokenizer-vocabulary-mismatch.teri", dynamic)

print(f"created {len(list(OUT.glob('*.teri')))} fixtures in {OUT}")

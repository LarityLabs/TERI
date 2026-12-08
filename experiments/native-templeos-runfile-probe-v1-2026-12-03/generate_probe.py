from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT = Path(r".").resolve(strict=True)
OUT = Path(__file__).resolve().parent / "inputs"
TARGET = 10108
HEAD = b'Print("RUNFILE_HEAD_OK");\r\n'
FUNCTION = b'U0 ProbeFile(){Print("RUNFILE_ENTRY_OK");}\r\n'
TAIL = b'Print("RUNFILE_TAIL_OK");\r\n'

remaining = TARGET - len(HEAD) - len(FUNCTION) - len(TAIL)
if remaining < 4:
    raise ValueError("Target cannot fit required markers")
full_lines = (remaining - 4) // 100
final_line_bytes = remaining - full_lines * 100
padding = (b"//" + b"P" * 96 + b"\r\n") * full_lines
padding += b"//" + b"P" * (final_line_bytes - 4) + b"\r\n"
data = HEAD + FUNCTION + padding + TAIL
if len(data) != TARGET:
    raise AssertionError(f"Generated {len(data)} bytes, expected {TARGET}")
if b"\x00" in data:
    raise AssertionError("NUL byte in HolyC source")

path = OUT / "TLMTEST.HC"
if path.exists() and path.read_bytes() != data:
    raise SystemExit(f"Refusing to overwrite different existing source: {path}")
path.write_bytes(data)
fnv = 0xCBF29CE484222325
for byte in data:
    fnv = ((fnv ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
manifest = {
    "schema": "teri-templeos-runfile-structure-probe-v1",
    "size_bytes": len(data),
    "sha256": hashlib.sha256(data).hexdigest().upper(),
    "fnv1a64": f"{fnv:016X}",
    "source_layout": "top-level head marker, one ProbeFile function, short line comments, top-level tail marker",
    "comment_line_count": full_lines + 1,
    "full_comment_line_bytes": 100,
    "final_comment_line_bytes": final_line_bytes,
    "markers": ["RUNFILE_HEAD_OK", "RUNFILE_TAIL_OK", "RUNFILE_ENTRY_OK"],
    "model_staged": False,
    "training_or_corpus_data": False,
}
manifest_path = OUT / "TLMTEST.manifest.json"
encoded = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
if manifest_path.exists() and manifest_path.read_bytes() != encoded:
    raise SystemExit(f"Refusing to overwrite different existing manifest: {manifest_path}")
manifest_path.write_bytes(encoded)
print(json.dumps({"source": str(path), **manifest}, indent=2))
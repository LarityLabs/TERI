from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
PATTERN = b"TERI-ORIGINAL-TEMPLEOS-FILEREAD-PROBE-V1\r\n"
SIZES = (1024, 4096, 8192, 10000, 10108, 10112)


def fnv1a64(data: bytes) -> str:
    value = 0xCBF29CE484222325
    for byte in data:
        value = ((value ^ byte) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{value:016X}"


def main() -> None:
    INPUTS.mkdir(parents=True, exist_ok=True)
    for size in SIZES:
        repetitions = (size + len(PATTERN) - 1) // len(PATTERN)
        payload = (PATTERN * repetitions)[:size]
        filename = f"PROBE-{size}.BIN"
        payload_path = INPUTS / filename
        if payload_path.exists():
            if payload_path.read_bytes() != payload:
                raise SystemExit(f"Refusing to overwrite nonmatching input: {payload_path}")
        else:
            payload_path.write_bytes(payload)

        manifest = {
            "schema": "teri-original-templeos-fileread-payload-v1",
            "size_bytes": size,
            "pattern_ascii": PATTERN.decode("ascii"),
            "sha256": hashlib.sha256(payload).hexdigest().upper(),
            "fnv1a64": fnv1a64(payload),
            "prefix_hex": payload[:16].hex().upper(),
            "prefix_ascii": payload[:16].decode("ascii"),
        }
        manifest_path = INPUTS / f"PROBE-{size}.manifest.json"
        if manifest_path.exists():
            if json.loads(manifest_path.read_text(encoding="utf-8")) != manifest:
                raise SystemExit(f"Refusing to overwrite nonmatching manifest: {manifest_path}")
        else:
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"file": filename, **manifest}, sort_keys=True))


if __name__ == "__main__":
    main()

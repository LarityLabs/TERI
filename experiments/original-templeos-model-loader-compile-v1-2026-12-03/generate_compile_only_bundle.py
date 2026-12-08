from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(r".").resolve(strict=True)
SOURCE = ROOT / "experiments/original-templeos-cleanroom-v2-load-2026-11-29/load-only/TLMTEST.HC"
OUT = Path(__file__).resolve().parent / "inputs"
EXPECTED_SOURCE_SHA256 = "CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E"
ENTRYPOINT = b'U0 ProbeLoad()\r\n{\r\n  "PROBE_SOURCE_ONLY_COMPILE_OK\\n";\r\n}\r\n'


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    source = SOURCE.read_bytes()
    source_hash = sha256(source)
    if source_hash != EXPECTED_SOURCE_SHA256:
        raise SystemExit(f"Pinned source hash mismatch: {source_hash}")
    pattern = re.compile(rb"U0 ProbeLoad\(\)\r?\n\{.*?\r?\n\}\r?\n?\Z", re.DOTALL)
    output, replacements = pattern.subn(lambda _: ENTRYPOINT, source)
    if replacements != 1 or not output.endswith(ENTRYPOINT):
        raise SystemExit(f"Expected exactly one final ProbeLoad body; replacements={replacements}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "TLMTEST.HC").write_bytes(output)
    manifest = {
        "schema": "teri-original-templeos-model-loader-compile-bundle-v1",
        "source_path": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "source_size_bytes": len(source),
        "source_sha256": source_hash,
        "derived_path": "inputs/TLMTEST.HC",
        "derived_size_bytes": len(output),
        "derived_sha256": sha256(output),
        "transformation": "Replace only the final ProbeLoad function body with a static source-only marker; preserve the exact loader, SHA-256, and tokenizer definitions before it.",
        "entrypoint": ENTRYPOINT.decode("ascii").replace("\r\n", "\n").rstrip("\n"),
        "model_staged": False,
        "model_load_invoked": False,
        "forward_or_inference_invoked": False,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

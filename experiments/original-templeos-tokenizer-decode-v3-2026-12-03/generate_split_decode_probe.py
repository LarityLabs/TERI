from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "experiments/original-templeos-model-generation-v1-2026-12-03/TLMTEST.HC"
COMBINED = ROOT / "experiments/original-templeos-tokenizer-decode-v2-2026-12-03/TLMTEST.HC"
MODEL = ROOT / "experiments/original-templeos-tokenizer-decode-v2-2026-12-03/MODEL.TER"
CHECKPOINT = ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"
OUT = Path(__file__).resolve().parent


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    base = BASE.read_bytes()
    combined = COMBINED.read_bytes()
    model = MODEL.read_bytes()
    if sha(base) != "388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD":
        raise RuntimeError("Verified generation source base changed")
    prefix = base.rstrip(b"\r\n")
    if not combined.startswith(prefix):
        raise RuntimeError("Combined probe no longer begins with the verified base")
    module = combined[len(prefix):].lstrip(b"\r\n")
    if not module.startswith(b"I64 TLMTokenizerDecode(") or b"U0 ProbeDecodeCall()" not in module:
        raise RuntimeError("Expected canonical decoder and decode probe are absent")
    if len(module) > 4096:
        raise RuntimeError(f"Decoder module unexpectedly large: {len(module)} bytes")
    (OUT / "TLMTEST.HC").write_bytes(base)
    (OUT / "DECODE.HC").write_bytes(module)
    (OUT / "MODEL.TER").write_bytes(model)
    manifest = {
        "schema": "teri-original-templeos-tokenizer-decode-probe-v3",
        "workspace": str(ROOT),
        "base_source": str(BASE.relative_to(ROOT)).replace("\\", "/"),
        "base_source_sha256": sha(base),
        "base_source_bytes": len(base),
        "decoder_module_bytes": len(module),
        "decoder_module_sha256": sha(module),
        "decoder_module_contains_definition_and_probe": True,
        "model_sha256": sha(model),
        "checkpoint_sha256": sha(CHECKPOINT.read_bytes()),
        "staging": [
            {"alias": "TLMTEST HC ", "source": "TLMTEST.HC", "role": "previously verified base loader and encoder"},
            {"alias": "DECODE  HC ", "source": "DECODE.HC", "role": "canonical decoder implementation and minimal caller"},
            {"alias": "MODEL   TER", "source": "MODEL.TER", "role": "same clean-room v2 checkpoint-derived model"},
        ],
        "limitations": [
            "The decoder module is tested only after the base module is loaded in original TempleOS.",
            "One five-byte ASCII round trip is exercised; broad tokenizer fuzzing and application integration are outside this probe.",
            "The model bytes and historical checkpoint are unchanged from the verified generation runs.",
        ],
    }
    (OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

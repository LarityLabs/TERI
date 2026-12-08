from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import teri_model  # noqa: E402

BASE = ROOT / "experiments/original-templeos-model-generation-v1-2026-12-03/TLMTEST.HC"
MODEL = ROOT / "experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri"
CHECKPOINT = ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"
OUT = Path(__file__).resolve().parent
EXPECTED = [65, 66, 67, 68, 69]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    base = BASE.read_bytes()
    if sha(base) != "388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD":
        raise RuntimeError("Verified generation source base changed")
    verification = teri_model.verify_model(MODEL, CHECKPOINT)
    if verification["status"] != "verified" or not all(verification["checks"].values()):
        raise RuntimeError(f"Model/checkpoint verification failed: {verification}")
    model = MODEL.read_bytes()
    code = r'''U0 ProbeDecodeCall()
{
  U8 input[5],decoded[8];
  I64 tokens[8],token_count,decoded_count,call_result,i;
  "DECODE_STAGE_START\n";
  if(!TLMModelLoadV1("C:/MODEL.TER")) { "DECODE_MODEL_LOAD_FAIL error=%d\n",TLMModelError; return; }
  input[0]=65; input[1]=66; input[2]=67; input[3]=68; input[4]=69;
  if(!TLMTokenizerEncode(input,5,tokens,8,&token_count)||token_count!=5) {
    "DECODE_TOKENIZE_FAIL error=%d count=%d\n",TLMTokenizerError,token_count; TLMModelFree(); return;
  }
  call_result=TLMTokenizerDecode(tokens,token_count,decoded,8,&decoded_count);
  "DECODE_CALL_RESULT result=%d count=%d error=%d\n",call_result,decoded_count,TLMTokenizerError;
  if(!call_result) { "DECODE_CALL_FAIL\n"; TLMModelFree(); return; }
  if(decoded_count!=5) { "DECODE_COUNT_FAIL count=%d\n",decoded_count; TLMModelFree(); return; }
  for(i=0;i<5;i++) if(decoded[i]!=input[i]) { "DECODE_MISMATCH index=%d got=%d expected=%d\n",i,decoded[i],input[i]; TLMModelFree(); return; }
  "DECODE_ROUNDTRIP_OK bytes=5\n";
  TLMModelFree();
  "DECODE_DONE\n";
}
'''
    source = base.rstrip(b"\r\n") + b"\r\n\r\n" + code.replace("\\n", "\\n").encode("ascii")
    # Decode the Python raw string's visible CRLF escapes into actual source newlines.
    source = source.replace(b"\\r\\n", b"\r\n")
    (OUT / "TLMTEST.HC").write_bytes(source)
    (OUT / "MODEL.TER").write_bytes(model)
    host = {
        "schema": "teri-original-templeos-tokenizer-decode-host-reference-v1",
        "source_bytes": [65, 66, 67, 68, 69],
        "encoded_token_ids": EXPECTED,
        "expected_decoded_bytes": EXPECTED,
        "model_sha256": sha(model),
        "checkpoint_sha256": sha(CHECKPOINT.read_bytes()),
        "checkpoint_step": verification["checkpoint"]["step"],
        "model_checkpoint_verification": verification,
        "datasets_read": [],
    }
    host_bytes = (json.dumps(host, indent=2, sort_keys=True) + "\n").encode("utf-8")
    (OUT / "host-reference.json").write_bytes(host_bytes)
    manifest = {
        "schema": "teri-original-templeos-tokenizer-decode-probe-v1",
        "workspace": str(ROOT),
        "base_source": str(BASE.relative_to(ROOT)).replace("\\", "/"),
        "base_source_sha256": sha(base),
        "tokenizer_source_sha256": sha((ROOT / "templeos/src/TLMTokenizer.HC").read_bytes()),
        "model_sha256": sha(model),
        "checkpoint_sha256": host["checkpoint_sha256"],
        "source_bytes": len(source),
        "source_sha256": sha(source),
        "host_reference_sha256": sha(host_bytes),
        "expected_bytes_and_tokens": EXPECTED,
        "probe_form": "direct assignment call followed by separate result checks",
        "limitations": ["One five-byte ASCII round trip is exercised.", "This is not broad tokenizer fuzzing or model-quality evidence."],
    }
    (OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
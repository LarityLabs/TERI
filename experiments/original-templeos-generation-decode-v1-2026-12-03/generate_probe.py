from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASE = ROOT / "experiments/original-templeos-tokenizer-decode-v3-2026-12-03/TLMTEST.HC"
DECODER = ROOT / "experiments/original-templeos-tokenizer-decode-v3-2026-12-03/DECODE.HC"
MODEL = ROOT / "experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri"
HOST_ORACLE = ROOT / "experiments/original-templeos-model-generation-v1-2026-12-03/host-generation-oracle.json"
MODULE = OUT / "DECODE2.HC"

PROBE = r'''
U0 ProbeGenerateDecode()
{
  U8 prompt[5],decoded[8];
  I64 tokens[10],expected[5],generated_tokens[8];
  I64 token_count,generated_count,decoded_count,i;
  expected[0]=119; expected[1]=32; expected[2]=101; expected[3]=114; expected[4]=101;
  prompt[0]=72; prompt[1]=101; prompt[2]=108; prompt[3]=108; prompt[4]=111;
  "GENDECODE_STAGE_START\n";
  if(!TLMModelLoadV1("C:/MODEL.TER")) {
    "GENDECODE_MODEL_LOAD_FAIL error=%d\n",TLMModelError; return;
  }
  if(!TLMTokenizerEncode(prompt,5,tokens,10,&token_count)||token_count!=5) {
    "GENDECODE_TOKENIZE_FAIL error=%d count=%d\n",TLMTokenizerError,token_count; TLMModelFree(); return;
  }
  if(!TLMGenerate(tokens,5,10,5,NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)) {
    "GENDECODE_RUN_FAIL error=%d\n",TLMGenerationError; TLMModelFree(); return;
  }
  if(generated_count!=5) {
    "GENDECODE_COUNT_FAIL count=%d\n",generated_count; TLMModelFree(); return;
  }
  for(i=0;i<5;i++) {
    if(tokens[5+i]!=expected[i]) {
      "GENDECODE_TOKEN_MISMATCH index=%d native=%d host=%d\n",i,tokens[5+i],expected[i]; TLMModelFree(); return;
    }
    generated_tokens[i]=tokens[5+i];
  }
  if(!TLMTokenizerDecode(generated_tokens,generated_count,decoded,8,&decoded_count)) {
    "GENDECODE_DECODE_FAIL error=%d\n",TLMTokenizerError; TLMModelFree(); return;
  }
  if(decoded_count!=5) {
    "GENDECODE_DECODE_COUNT_FAIL count=%d\n",decoded_count; TLMModelFree(); return;
  }
  for(i=0;i<5;i++) if(decoded[i]!=expected[i]) {
    "GENDECODE_BYTE_MISMATCH index=%d native=%d host=%d\n",i,decoded[i],expected[i]; TLMModelFree(); return;
  }
  "GENDECODE_TOKEN_IDS";
  for(i=0;i<5;i++) " %d",tokens[5+i];
  "\nGENDECODE_OUTPUT_BYTES";
  for(i=0;i<5;i++) " %d",decoded[i];
  "\nGENERATION_DECODE_PARITY_OK bytes=5\n";
  TLMModelFree();
  "GENDECODE_DONE\n";
}
'''


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


base = BASE.read_bytes()
decoder = DECODER.read_bytes()
model = MODEL.read_bytes()
host_oracle_bytes = HOST_ORACLE.read_bytes()
host_oracle = json.loads(host_oracle_bytes)
expected_generated = [119, 32, 101, 114, 101]
if host_oracle.get("generated_token_ids") != expected_generated:
    raise RuntimeError("Host generation oracle no longer matches this fixture")
if sha(base) != "388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD":
    raise RuntimeError("Verified base source changed")
if sha(decoder) != "3056E4A5F8D21EAC27573B6454769ECE7537759519804A5230F59C76063B1272":
    raise RuntimeError("Verified decoder module changed")
if sha(model) != "AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E":
    raise RuntimeError("Verified model changed")

module = decoder.rstrip(b"\r\n") + b"\r\n\r\n" + PROBE.encode("ascii").replace(b"\n", b"\r\n").lstrip(b"\r\n")
MODULE.write_bytes(module)
manifest = {
    "schema": "teri-original-templeos-generation-decode-v1",
    "workspace": str(ROOT),
    "base_source": {
        "path": str(BASE.relative_to(ROOT)).replace("\\", "/"),
        "bytes": len(base),
        "sha256": sha(base),
    },
    "decoder_source": {
        "path": str(DECODER.relative_to(ROOT)).replace("\\", "/"),
        "bytes": len(decoder),
        "sha256": sha(decoder),
    },
    "generated_module": {
        "path": "DECODE2.HC",
        "bytes": len(module),
        "sha256": sha(module),
    },
    "model": {
        "path": str(MODEL.relative_to(ROOT)).replace("\\", "/"),
        "bytes": len(model),
        "sha256": sha(model),
        "parameters": 172544,
    },
    "host_reference": {
        "path": str(HOST_ORACLE.relative_to(ROOT)).replace("\\", "/"),
        "bytes": len(host_oracle_bytes),
        "sha256": sha(host_oracle_bytes),
        "generated_token_ids": host_oracle["generated_token_ids"],
    },
    "prompt_bytes": [72, 101, 108, 108, 111],
    "expected_generated_token_ids": expected_generated,
    "expected_decoded_bytes": expected_generated,
    "guest_commands": [
        "ExeFile2(\"C:/TLMTEST.HC\");",
        "ExeFile2(\"C:/DECODE2.HC\");",
        "ProbeGenerateDecode;",
    ],
    "limitations": [
        "One checkpoint, one five-byte prompt, and five greedy output tokens are exercised.",
        "This is an end-to-end TempleOS generation-to-byte-decoding fixture, not a language-quality or application claim.",
        "No training, validation, or final-evaluation data is accessed.",
    ],
}
(OUT / "source-manifest.json").write_text(
    json.dumps(manifest, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
)
print(json.dumps(manifest, indent=2, sort_keys=True))

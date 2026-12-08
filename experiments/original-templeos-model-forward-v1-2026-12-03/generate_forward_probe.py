from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

print("FORWARD_ORACLE importing TERI model tooling", flush=True)
from tools import teri_model  # noqa: E402
from tools.teri_training import TeriLM  # noqa: E402
print("FORWARD_ORACLE TERI tooling imported", flush=True)

BASE_SOURCE = ROOT / "experiments/original-templeos-model-load-tokenizer-global-v1-2026-12-03/bundle/TLMTEST.HC"
MODEL_SOURCE = ROOT / "templeos/src/TLMModelV1.HC"
MODEL_PATH = ROOT / "experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri"
CHECKPOINT = ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"
OUT = Path(__file__).resolve().parent

EXPECTED_BASE_SHA256 = "AE814A006B7FC253133EC014367A3C9C692B9B2E0B9A984B7DAD441E01A92E0E"
EXPECTED_MODEL_SHA256 = "AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E"
TOKENS = [ord(c) for c in "Hello"]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def extract_function(source: bytes, signature: bytes) -> bytes:
    start = source.find(signature)
    if start < 0 or source.find(signature, start + len(signature)) >= 0:
        raise ValueError(f"Expected exactly one function {signature!r}")
    brace = source.find(b"{", start)
    if brace < 0:
        raise ValueError(f"Function has no body: {signature!r}")
    depth = 0
    for pos in range(brace, len(source)):
        if source[pos] == ord("{"):
            depth += 1
        elif source[pos] == ord("}"):
            depth -= 1
            if depth == 0:
                return source[start : pos + 1]
    raise ValueError(f"Unclosed function body: {signature!r}")


def host_reference() -> tuple[list[float], dict[str, object]]:
    print("FORWARD_ORACLE importing PyTorch", flush=True)
    import torch

    print(f"FORWARD_ORACLE PyTorch imported {torch.__version__}", flush=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    verification = teri_model.verify_model(MODEL_PATH, CHECKPOINT)
    print("FORWARD_ORACLE model/checkpoint verified", flush=True)
    if verification["status"] != "verified" or not all(verification["checks"].values()):
        raise RuntimeError(f"Model/checkpoint identity verification failed: {verification}")
    _, state, dimensions = teri_model.load_checkpoint_model(CHECKPOINT)
    if dimensions != {"vocab_size": 128, "embed_dim": 128, "context_len": 64, "ff_dim": 256}:
        raise RuntimeError(f"Unexpected model dimensions: {dimensions}")
    model = TeriLM(**dimensions)
    print("FORWARD_ORACLE model constructed", flush=True)
    model.load_state_dict(state, strict=True)
    model = model.double().eval()
    with torch.inference_mode():
        logits = model(torch.tensor([TOKENS], dtype=torch.long))[0, -1].cpu().tolist()
    print("FORWARD_ORACLE forward pass complete", flush=True)
    if len(logits) != 128 or not all(math.isfinite(value) for value in logits):
        raise RuntimeError("Host reference logits are not a finite 128-value vector")
    details: dict[str, object] = {
        "reference": "tools.teri_training.TeriLM from checkpoint-1000.pt, converted to float64 and evaluated on CPU",
        "input_text_ascii": "Hello",
        "input_token_ids": TOKENS,
        "torch_version": torch.__version__,
        "dimensions": dimensions,
        "checkpoint_step": verification["checkpoint"]["step"],
        "model_file_sha256": sha256(MODEL_PATH.read_bytes()),
        "checkpoint_sha256": sha256(CHECKPOINT.read_bytes()),
        "model_checkpoint_verification": verification,
        "host_argmax": max(range(len(logits)), key=logits.__getitem__),
        "logits": logits,
    }
    return [float(value) for value in logits], details


def main() -> None:
    base = BASE_SOURCE.read_bytes()
    model_source = MODEL_SOURCE.read_bytes()
    if sha256(base) != EXPECTED_BASE_SHA256:
        raise RuntimeError("Previously verified model-loader/tokenizer bundle changed")
    model_hash = sha256(MODEL_PATH.read_bytes())
    if model_hash != EXPECTED_MODEL_SHA256:
        raise RuntimeError(f"Clean-room model hash mismatch: {model_hash}")

    canonical_forward = extract_function(model_source, b"I64 TLMForwardLast(")
    for signature in (b"I64 TLMFiniteValue(", b"U0 TLMForwardFreeBuffers("):
        if extract_function(base, signature) != extract_function(model_source, signature):
            raise RuntimeError(f"Previously verified bundle helper differs from canonical source: {signature!r}")
    logits, oracle = host_reference()
    oracle_bytes = (json.dumps(oracle, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    (OUT / "host-oracle.json").write_bytes(oracle_bytes)

    assignments = "\r\n".join(
        f"  expected[{index}]={value:.17g};" for index, value in enumerate(logits)
    )
    samples = (0, 17, 42, 63, 72, 95, 111, 127)
    sample_lines = "\r\n".join(
        f'  "PROBE_LOGIT_SAMPLE index=%d native=%.15f host=%.15f\\n",'
        f'{index},logits[{index}],expected[{index}];'
        for index in samples
    )
    probe_text = f'''\r\n\r\nU0 ProbeForward()\r\n{{\r\n  U8 prompt[5];\r\n  I64 tokens[8],token_count,i,native_best,host_best,worst;\r\n  F64 logits[128],expected[128],difference,max_difference;\r\n{assignments}\r\n  prompt[0]=72; prompt[1]=101; prompt[2]=108; prompt[3]=108; prompt[4]=111;\r\n  "PROBE_FORWARD_STAGE_START\\n";\r\n  if(!TLMModelLoadV1("C:/MODEL.TER")) {{\r\n    "PROBE_FORWARD_MODEL_LOAD_FAIL error=%d\\n",TLMModelError; return;\r\n  }}\r\n  "PROBE_FORWARD_MODEL_LOAD_OK params=%d\\n",TLMParameterCount;\r\n  if(!TLMTokenizerEncode(prompt,5,tokens,8,&token_count)) {{\r\n    "PROBE_FORWARD_TOKENIZE_FAIL error=%d\\n",TLMTokenizerError; return;\r\n  }}\r\n  if(token_count!=5||tokens[0]!=72||tokens[1]!=101||tokens[2]!=108||tokens[3]!=108||tokens[4]!=111) {{\r\n    "PROBE_FORWARD_TOKEN_IDS_FAIL count=%d ids=%d,%d,%d,%d,%d\\n",\r\n      token_count,tokens[0],tokens[1],tokens[2],tokens[3],tokens[4]; return;\r\n  }}\r\n  "PROBE_FORWARD_TOKENIZE_OK count=%d ids=%d,%d,%d,%d,%d\\n",\r\n    token_count,tokens[0],tokens[1],tokens[2],tokens[3],tokens[4];\r\n  if(!TLMForwardLast(tokens,token_count,logits)) {{\r\n    "PROBE_FORWARD_KERNEL_FAIL\\n"; return;\r\n  }}\r\n  native_best=0; host_best=0; worst=0; max_difference=0;\r\n  for(i=0;i<TLMVocab;i++) {{\r\n    if(!TLMFiniteValue(logits[i])) {{ "PROBE_FORWARD_NONFINITE index=%d\\n",i; return; }}\r\n    difference=Abs(logits[i]-expected[i]);\r\n    if(difference>max_difference) {{ max_difference=difference; worst=i; }}\r\n    if(logits[i]>logits[native_best]) native_best=i;\r\n    if(expected[i]>expected[host_best]) host_best=i;\r\n  }}\r\n  "PROBE_FORWARD_RESULT count=%d native_argmax=%d host_argmax=%d max_abs_delta=%.15f worst_index=%d\\n",\r\n    TLMVocab,native_best,host_best,max_difference,worst;\r\n{sample_lines}\r\n  if(native_best!=host_best||max_difference>0.000001) {{\r\n    "PROBE_FORWARD_PARITY_FAIL\\n"; TLMModelFree(); return;\r\n  }}\r\n  "PROBE_FORWARD_PARITY_OK tolerance=0.000001\\n";\r\n  TLMModelFree();\r\n  "PROBE_FORWARD_DONE\\n";\r\n}}\r\n'''.encode("ascii")

    probe_marker = b"U0 ProbeLoad()"
    marker = base.find(probe_marker)
    if marker < 0 or base.find(probe_marker, marker + 1) >= 0:
        raise RuntimeError("Verified input bundle does not have exactly one final ProbeLoad function")
    prefix = base[:marker].rstrip(b"\r\n")
    output = prefix + b"\r\n\r\n" + canonical_forward + probe_text
    (OUT / "TLMTEST.HC").write_bytes(output)
    (OUT / "MODEL.TER").write_bytes(MODEL_PATH.read_bytes())

    manifest = {
        "schema": "teri-original-templeos-model-forward-probe-v1",
        "workspace": str(ROOT),
        "base_source": str(BASE_SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "base_source_bytes": len(base),
        "base_source_sha256": sha256(base),
        "canonical_model_source": str(MODEL_SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "canonical_model_source_sha256": sha256(model_source),
        "forward_function_source_sha256": sha256(canonical_forward),
        "verified_helpers_match_canonical_source": True,
        "model_path": str(MODEL_PATH.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_path": str(CHECKPOINT.relative_to(ROOT)).replace("\\", "/"),
        "model_sha256": model_hash,
        "checkpoint_sha256": oracle["checkpoint_sha256"],
        "generated_source_bytes": len(output),
        "generated_source_sha256": sha256(output),
        "generated_model_bytes": len(MODEL_PATH.read_bytes()),
        "token_ids": TOKENS,
        "input_construction": "Five explicit ASCII byte assignments avoid TempleOS local string-array initializer behavior observed in the first probe.",
        "host_oracle_sha256": sha256(oracle_bytes),
        "parity_rule": "All 128 logits finite; exact argmax match; maximum absolute logit delta <= 1e-6.",
        "limitations": [
            "One clean-room checkpoint and one five-byte prompt are exercised.",
            "A forward pass and numerical parity do not establish useful language capability, training, or generation quality.",
        ],
    }
    (OUT / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

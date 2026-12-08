from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import teri_model  # noqa: E402
from tools.teri_training import TeriLM  # noqa: E402

BASE_SOURCE = ROOT / "experiments/original-templeos-model-generation-v1-2026-12-03/TLMTEST.HC"
GENERATION_SOURCE = ROOT / "templeos/src/TLMGeneration.HC"
MODEL_PATH = ROOT / "experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri"
CHECKPOINT = ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"
OUT = Path(__file__).resolve().parent
MAX_NEW = 2
CASES = {
    "nul_token": {"prompt": [0], "max_new": MAX_NEW},
    "del_token": {"prompt": [127], "max_new": MAX_NEW},
    "context_64": {"prompt": list(range(64)), "max_new": MAX_NEW},
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def make_host_oracle() -> dict[str, object]:
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    verification = teri_model.verify_model(MODEL_PATH, CHECKPOINT)
    if verification["status"] != "verified" or not all(verification["checks"].values()):
        raise RuntimeError(f"Model/checkpoint identity verification failed: {verification}")
    _, state, dims = teri_model.load_checkpoint_model(CHECKPOINT)
    model = TeriLM(**dims)
    model.load_state_dict(state, strict=True)
    model = model.double().eval()
    results: dict[str, object] = {}
    with torch.inference_mode():
        for name, case in CASES.items():
            seq = list(case["prompt"])
            generated: list[int] = []
            for _ in range(int(case["max_new"])):
                context = seq[-dims["context_len"]:]
                logits = model(torch.tensor([context], dtype=torch.long))[0, -1]
                if not bool(torch.isfinite(logits).all()):
                    raise RuntimeError(f"Non-finite logits in host case {name}")
                token = int(torch.argmax(logits).item())
                generated.append(token)
                seq.append(token)
            results[name] = {
                "prompt_token_ids": list(case["prompt"]),
                "max_new_tokens": int(case["max_new"]),
                "generated_token_ids": generated,
                "full_token_ids": seq,
            }
    return {
        "schema": "teri-original-templeos-generation-cases-host-oracle-v1",
        "reference": "tools.teri_training.TeriLM; CPU PyTorch float64; per-step greedy argmax",
        "torch_version": torch.__version__,
        "model_path": str(MODEL_PATH.relative_to(ROOT)).replace("\\", "/"),
        "model_sha256": sha256(MODEL_PATH.read_bytes()),
        "checkpoint_path": str(CHECKPOINT.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_sha256": sha256(CHECKPOINT.read_bytes()),
        "checkpoint_step": verification["checkpoint"]["step"],
        "model_checkpoint_verification": verification,
        "sampling": {"temperature": 0.0, "top_k": 0, "top_p": 1.0, "repetition_penalty": 1.0, "repeat_window": 0, "seed": 77},
        "cases": results,
        "too_long_case": {"prompt_token_ids": list(range(65)), "expected_rejection_error": 2, "expected_generated_count": 0},
        "datasets_read": [],
    }


def main() -> None:
    import torch

    torch.set_num_threads(1)
    base = BASE_SOURCE.read_bytes()
    base_hash = "388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD"
    if sha256(base) != base_hash:
        raise RuntimeError("The verified original-TempleOS generation source changed")
    if sha256(MODEL_PATH.read_bytes()) != "AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E":
        raise RuntimeError("Clean-room model hash differs from the verified native generation model")
    oracle = make_host_oracle()
    oracle_bytes = (json.dumps(oracle, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    (OUT / "host-oracle.json").write_bytes(oracle_bytes)
    (OUT / "MODEL.TER").write_bytes(MODEL_PATH.read_bytes())
    o = oracle["cases"]
    nul = o["nul_token"]["generated_token_ids"]
    dele = o["del_token"]["generated_token_ids"]
    ctx = o["context_64"]["generated_token_ids"]
    prefix = "\r\n\r\nU0 ProbeGenerationCases()\r\n{\r\n"
    lines = [
        "  U8 input[65];",
        "  I64 tokens[68],token_count,generated_count,i;",
        '  "GENCASE_STAGE_START\\n";',
        '  if(!TLMModelLoadV1("C:/MODEL.TER")) { "GENCASE_MODEL_LOAD_FAIL error=%d\\n",TLMModelError; return; }',
        "  input[0]=0;",
        '  if(!TLMTokenizerEncode(input,1,tokens,68,&token_count)||token_count!=1||tokens[0]!=0) { "GENCASE_NUL_TOKENIZE_FAIL error=%d count=%d\\n",TLMTokenizerError,token_count; TLMModelFree(); return; }',
        f'  if(!TLMGenerate(tokens,1,68,2,NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)||generated_count!=2||tokens[1]!={nul[0]}||tokens[2]!={nul[1]}) {{ "GENCASE_NUL_FAIL error=%d count=%d ids=%d,%d\\n",TLMGenerationError,generated_count,tokens[1],tokens[2]; TLMModelFree(); return; }}',
        '  "GENCASE_NUL_IDS %d %d\\n",tokens[1],tokens[2];',
        "  input[0]=127;",
        '  if(!TLMTokenizerEncode(input,1,tokens,68,&token_count)||token_count!=1||tokens[0]!=127) { "GENCASE_DEL_TOKENIZE_FAIL error=%d count=%d\\n",TLMTokenizerError,token_count; TLMModelFree(); return; }',
        f'  if(!TLMGenerate(tokens,1,68,2,NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)||generated_count!=2||tokens[1]!={dele[0]}||tokens[2]!={dele[1]}) {{ "GENCASE_DEL_FAIL error=%d count=%d ids=%d,%d\\n",TLMGenerationError,generated_count,tokens[1],tokens[2]; TLMModelFree(); return; }}',
        '  "GENCASE_DEL_IDS %d %d\\n",tokens[1],tokens[2];',
        "  for(i=0;i<64;i++) input[i]=i;",
        '  if(!TLMTokenizerEncode(input,64,tokens,68,&token_count)||token_count!=64) { "GENCASE_CTX_TOKENIZE_FAIL error=%d count=%d\\n",TLMTokenizerError,token_count; TLMModelFree(); return; }',
        "  for(i=0;i<64;i++) if(tokens[i]!=i) { \"GENCASE_CTX_TOKEN_MISMATCH index=%d\\n\",i; TLMModelFree(); return; }",
        f'  if(!TLMGenerate(tokens,64,68,2,NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)||generated_count!=2||tokens[64]!={ctx[0]}||tokens[65]!={ctx[1]}) {{ "GENCASE_CTX64_FAIL error=%d count=%d ids=%d,%d\\n",TLMGenerationError,generated_count,tokens[64],tokens[65]; TLMModelFree(); return; }}',
        '  "GENCASE_CTX64_IDS %d %d\\n",tokens[64],tokens[65];',
        "  for(i=0;i<65;i++) input[i]=i;",
        '  if(!TLMTokenizerEncode(input,65,tokens,68,&token_count)||token_count!=65) { "GENCASE_OVERCTX_TOKENIZE_FAIL error=%d count=%d\\n",TLMTokenizerError,token_count; TLMModelFree(); return; }',
        '  if(TLMGenerate(tokens,65,68,1,NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)||TLMGenerationError!=2||generated_count!=0) { "GENCASE_OVERCTX_ACCEPTED error=%d count=%d\\n",TLMGenerationError,generated_count; TLMModelFree(); return; }',
        '  "GENCASE_OVERCTX_REJECTED error=%d\\n",TLMGenerationError;',
        '  TLMModelFree(); "GENERATION_CASES_PARITY_OK\\nGENERATION_CASES_DONE\\n";',
        "}",
    ]
    body = "\r\n".join(lines) + "\r\n"
    source = base.rstrip(b"\r\n") + prefix.encode("ascii") + body.encode("ascii")
    (OUT / "TLMTEST.HC").write_bytes(source)
    generation_bytes = GENERATION_SOURCE.read_bytes()
    manifest = {
        "schema": "teri-original-templeos-generation-cases-source-manifest-v1",
        "workspace": str(ROOT),
        "base_source": str(BASE_SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "base_source_sha256": sha256(base),
        "generation_source": str(GENERATION_SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "generation_source_sha256": sha256(generation_bytes),
        "model_copy_path": "MODEL.TER",
        "model_sha256": oracle["model_sha256"],
        "checkpoint_sha256": oracle["checkpoint_sha256"],
        "host_oracle_path": "host-oracle.json",
        "host_oracle_sha256": sha256(oracle_bytes),
        "generated_source_bytes": len(source),
        "generated_source_sha256": sha256(source),
        "cases": {name: {"prompt_token_ids": v["prompt_token_ids"], "expected_generated_token_ids": v["generated_token_ids"]} for name,v in o.items()},
        "too_long_case": oracle["too_long_case"],
        "checks": ["byte tokenizer identity for token 0, token 127, and IDs 0..63", "two greedy steps for each valid prompt match the host rollout", "a prompt exactly at context length 64 generates across the rolling window", "a 65-token prompt is rejected with TLMGenerationError 2 and generated_count 0"],
        "limitations": ["One checkpoint and three valid prompts are exercised.", "No language-quality, UI, training, persistence, or performance claim is made."],
    }
    (OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

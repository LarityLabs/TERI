from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import teri_model  # noqa: E402
from tools.teri_training import TeriLM  # noqa: E402

BASE_FORWARD = ROOT / "experiments/original-templeos-model-forward-v1-2026-12-03/TLMTEST.HC"
GENERATION_SOURCE = ROOT / "templeos/src/TLMGeneration.HC"
MODEL_PATH = ROOT / "experiments/cleanroom-v2-2026-11-28/TERI-cleanroom-v2.teri"
CHECKPOINT = ROOT / "experiments/cleanroom-v2-2026-11-28/checkpoint-1000.pt"
OUT = Path(__file__).resolve().parent
TOKENS = [ord(c) for c in "Hello"]
MAX_NEW = 5


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def host_greedy_tokens() -> tuple[list[int], dict[str, object]]:
    import torch

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    verification = teri_model.verify_model(MODEL_PATH, CHECKPOINT)
    if verification["status"] != "verified" or not all(verification["checks"].values()):
        raise RuntimeError(f"Model/checkpoint identity verification failed: {verification}")
    _, state, dimensions = teri_model.load_checkpoint_model(CHECKPOINT)
    model = TeriLM(**dimensions)
    model.load_state_dict(state, strict=True)
    model = model.double().eval()
    generated: list[int] = []
    sequence = list(TOKENS)
    with torch.inference_mode():
        for _ in range(MAX_NEW):
            context = sequence[-dimensions["context_len"] :]
            logits = model(torch.tensor([context], dtype=torch.long))[0, -1]
            if not bool(torch.isfinite(logits).all()):
                raise RuntimeError("Host generation produced a non-finite logit")
            next_token = int(torch.argmax(logits).item())
            generated.append(next_token)
            sequence.append(next_token)
    details: dict[str, object] = {
        "reference": "tools.teri_training.TeriLM; CPU PyTorch float64; greedy argmax at each autoregressive step",
        "torch_version": torch.__version__,
        "model_path": str(MODEL_PATH.relative_to(ROOT)).replace("\\", "/"),
        "model_sha256": sha256(MODEL_PATH.read_bytes()),
        "checkpoint_path": str(CHECKPOINT.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_sha256": sha256(CHECKPOINT.read_bytes()),
        "checkpoint_step": verification["checkpoint"]["step"],
        "model_checkpoint_verification": verification,
        "prompt_ascii": "Hello",
        "prompt_token_ids": TOKENS,
        "max_new_tokens": MAX_NEW,
        "temperature": 0.0,
        "top_k": 0,
        "top_p": 1.0,
        "repetition_penalty": 1.0,
        "repeat_window": 0,
        "seed": 77,
        "generated_token_ids": generated,
        "full_token_ids": sequence,
        "final_greedy_argmax": generated[-1],
        "datasets_read": [],
    }
    return generated, details


def main() -> None:
    import torch

    torch.set_num_threads(1)
    base = BASE_FORWARD.read_bytes()
    generation = GENERATION_SOURCE.read_bytes()
    if sha256(base) != "7411B65580799CD883F73F67BC5B7C48172378C4C82B9BBA2F154EAD05D4B1E9":
        raise RuntimeError("Previously verified loader/tokenizer/forward source changed")
    if sha256(MODEL_PATH.read_bytes()) != "AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E":
        raise RuntimeError("Clean-room model hash differs from the verified forward-pass model")
    verification = teri_model.verify_model(MODEL_PATH, CHECKPOINT)
    if verification["status"] != "verified" or not all(verification["checks"].values()):
        raise RuntimeError(f"Model/checkpoint identity verification failed: {verification}")
    generated, oracle = host_greedy_tokens()
    oracle_bytes = (json.dumps(oracle, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    (OUT / "host-generation-oracle.json").write_bytes(oracle_bytes)

    prefix = base[: base.index(b"U0 ProbeForward()")].rstrip(b"\r\n")
    expected = "\r\n".join(f"  expected[{i}]={token};" for i, token in enumerate(generated))
    probe = f'''\r\n\r\n{generation.decode("ascii")}\r\n\r\nU0 ProbeGenerate()\r\n{{\r\n  U8 prompt[5];\r\n  I64 tokens[10],expected[5],token_count,generated_count,i;\r\n{expected}\r\n  prompt[0]=72; prompt[1]=101; prompt[2]=108; prompt[3]=108; prompt[4]=111;\r\n  "GENERATION_STAGE_START\\n";\r\n  if(!TLMModelLoadV1("C:/MODEL.TER")) {{\r\n    "GENERATION_MODEL_LOAD_FAIL error=%d\\n",TLMModelError; return;\r\n  }}\r\n  if(!TLMTokenizerEncode(prompt,5,tokens,10,&token_count)||token_count!=5) {{\r\n    "GENERATION_TOKENIZE_FAIL error=%d count=%d\\n",TLMTokenizerError,token_count; return;\r\n  }}\r\n  if(!TLMGenerate(tokens,5,10,{MAX_NEW},NULL,0,0.0,0,1.0,1.0,0,77,&generated_count)) {{\r\n    "GENERATION_RUN_FAIL error=%d\\n",TLMGenerationError; TLMModelFree(); return;\r\n  }}\r\n  if(generated_count!={MAX_NEW}) {{\r\n    "GENERATION_COUNT_FAIL count=%d\\n",generated_count; TLMModelFree(); return;\r\n  }}\r\n  "GENERATION_TOKEN_IDS";\r\n  for(i=0;i<generated_count;i++) {{\r\n    " %d",tokens[5+i];\r\n    if(tokens[5+i]!=expected[i]) {{\r\n      "\\nGENERATION_TOKEN_MISMATCH index=%d native=%d host=%d\\n",i,tokens[5+i],expected[i]; TLMModelFree(); return;\r\n    }}\r\n  }}\r\n  "\\n";\r\n  "GENERATION_PARITY_OK prompt_count=%d generated_count=%d\\n",token_count,generated_count;\r\n  TLMModelFree();\r\n  "GENERATION_DONE\\n";\r\n}}\r\n'''.encode("ascii")
    source = prefix + b"\r\n\r\n" + probe
    model_bytes = MODEL_PATH.read_bytes()
    (OUT / "TLMTEST.HC").write_bytes(source)
    (OUT / "MODEL.TER").write_bytes(model_bytes)
    manifest = {
        "schema": "teri-original-templeos-model-generation-probe-v1",
        "workspace": str(ROOT),
        "base_forward_source": str(BASE_FORWARD.relative_to(ROOT)).replace("\\", "/"),
        "base_forward_source_sha256": sha256(base),
        "generation_source": str(GENERATION_SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "generation_source_sha256": sha256(generation),
        "model_path": str(MODEL_PATH.relative_to(ROOT)).replace("\\", "/"),
        "model_sha256": sha256(model_bytes),
        "checkpoint_sha256": oracle["checkpoint_sha256"],
        "host_oracle_path": "host-generation-oracle.json",
        "host_oracle_sha256": sha256(oracle_bytes),
        "generated_source_bytes": len(source),
        "generated_source_sha256": sha256(source),
        "prompt_token_ids": TOKENS,
        "max_new_tokens": MAX_NEW,
        "sampling": {"temperature": 0.0, "top_k": 0, "top_p": 1.0, "repetition_penalty": 1.0, "repeat_window": 0, "seed": 77},
        "expected_generated_token_ids": generated,
        "checks": ["native TLMGenerate uses TLMForwardLast and greedy TLMSampleToken", "native tokenizer encode IDs match", "all five generated IDs match the independent host sequence", "native greedy generation IDs match independent host autoregressive IDs"],
        "limitations": ["One checkpoint, one five-byte prompt, and five greedy tokens are exercised.", "This does not establish language quality, variable-context parity, native training, or checkpoint persistence."],
    }
    (OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

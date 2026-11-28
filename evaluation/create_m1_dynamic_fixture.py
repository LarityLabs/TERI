#!/usr/bin/env python3
"""Create a deterministic tiny TERIModel fixture and its independent logits."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.teri_model import pack_checkpoint  # noqa: E402


OUT = ROOT / "experiments" / "m1-format-smoke" / "dynamic-fixture"
OUT.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(1)
generator = torch.Generator().manual_seed(314159)
vocab, embed, context, ff = 7, 4, 3, 6

def randn(shape: tuple[int, ...], scale: float = 0.15) -> torch.Tensor:
    return torch.randn(shape, generator=generator, dtype=torch.float64) * scale

state = {
    "e": randn((vocab, embed)),
    "pos": randn((context, embed)),
    "q.weight": randn((embed, embed)),
    "k.weight": randn((embed, embed)),
    "v.weight": randn((embed, embed)),
    "o.weight": randn((embed, embed)),
    "f.weight": randn((ff, embed)),
    "f.bias": randn((ff,)),
    "g.weight": randn((embed, ff)),
    "g.bias": randn((embed,)),
    "out.weight": randn((vocab, embed)),
    "out.bias": randn((vocab,)),
}
checkpoint_path = OUT / "checkpoint.pt"
torch.save({"step": 0, "model": state}, checkpoint_path)
pack_checkpoint(checkpoint_path, OUT / "model.teri", "fp32", overwrite=True)

def forward(tokens: list[int]) -> torch.Tensor:
    ids = torch.tensor(tokens, dtype=torch.long)
    x = state["e"][ids] + state["pos"][: len(tokens)]
    q = F.linear(x, state["q.weight"])
    k = F.linear(x, state["k.weight"])
    v = F.linear(x, state["v.weight"])
    attention = ((q[-1] @ k.T) / embed**0.5).softmax(dim=-1)
    context_vector = attention @ v
    h1 = x[-1] + F.linear(context_vector, state["o.weight"])
    hidden = h1 + F.linear(F.linear(h1, state["f.weight"], state["f.bias"]).relu(),
                           state["g.weight"], state["g.bias"])
    return F.linear(hidden, state["out.weight"], state["out.bias"])

seed = [1, 4, 2]
with torch.no_grad():
    first_logits = forward(seed).tolist()
    tokens = seed.copy()
    generated = []
    for _ in range(5):
        next_token = int(forward(tokens[-context:]).argmax())
        generated.append(next_token)
        tokens.append(next_token)

(OUT / "reference.json").write_text(
    json.dumps({
        "seed_tokens": seed,
        "first_logits": first_logits,
        "tokens": generated,
        "text": None,
        "dimensions": {"vocab_size": vocab, "embed_dim": embed,
                       "context_len": context, "ff_dim": ff},
    }, indent=2) + "\n",
    encoding="utf-8",
    newline="\n",
)
print(json.dumps({"fixture": str(OUT), "dimensions": [vocab, embed, context, ff],
                  "generated_tokens": generated}, indent=2))

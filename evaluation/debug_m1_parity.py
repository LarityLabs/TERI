import pathlib
import torch
import math

p = pathlib.Path(__file__).resolve().parents[1] / "baseline" / "TERRY-v003"
ns = {"__file__": str(p / "train.py")}
exec((p / "train.py").read_text().split("def corpus():")[0], ns)
m = ns["LM"]()
ck = torch.load(p / "checkpoint.pt", weights_only=True)
m.load_state_dict(ck["model"])
m.eval()
t = torch.tensor([[ord(c) for c in "U0 Test() {\n"]], dtype=torch.long)
with torch.no_grad():
    x = m.e[t][0] + m.pos[:12]
    q = m.q(x)
    k = m.k(x)
    v = m.v(x)
    scores = q[-1] @ k.T / math.sqrt(128)
    attention = scores.softmax(-1)
    context = attention @ v
    h1 = x[-1] + m.o(context)
    ff = m.f(h1).relu()
    h2 = h1 + m.g(ff)
    logits = m.out(h2)

for name, value in (("X", x[-1]), ("Q", q[-1]), ("K", k[-1]), ("V", v[-1]),
                    ("A", attention), ("C", context), ("H1", h1), ("F", ff),
                    ("H2", h2), ("LOGITS", logits)):
    selected = enumerate(value) if name == "A" else enumerate(value[:3])
    for index, item in selected:
        print(f"PY_{name} {index} {float(item):.12f}")

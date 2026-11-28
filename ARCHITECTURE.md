# Architecture

## Historical checkpoint

The archived TERRY v0.0.3 model uses a single causal self-attention layer with 128-dimensional embeddings, context length 64, vocabulary size 128, and a 256-unit ReLU feed-forward layer. The reported parameter count is 172,544.

The Python implementation stores learned tensors in a PyTorch checkpoint. `export.py` writes twelve arrays as little-endian FP64 values. `Terry.HC` uses fixed compile-time dimensions and computes each new token from the full context prefix.

## Current TERI design

No replacement architecture has been implemented or selected. TERI will retain a conventional transformer as a measurable baseline while configuration-driven alternatives are evaluated.

## Runtime boundary

Aiwnios is a development runtime. Only execution in an unmodified original TempleOS environment can pass the native compatibility gate.

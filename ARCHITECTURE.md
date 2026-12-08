# Architecture

## Historical checkpoint

The archived TERRY v0.0.3 model uses a single causal self-attention layer with 128-dimensional embeddings, context length 64, vocabulary size 128, and a 256-unit ReLU feed-forward layer. The reported parameter count is 172,544.

The Python implementation stores learned tensors in a PyTorch checkpoint. `export.py` writes twelve arrays as little-endian FP64 values. `Terry.HC` uses fixed compile-time dimensions and computes each new token from the full context prefix.

## Current TERI design

The architecture-1 transformer remains the established compatibility and runtime control. A separate versioned experimental API now implements 15 architecture families for host-side training and comparison; it does not alter TERIModel v1 or the original TempleOS architecture-code-1 reader. No replacement architecture has been selected. See `experiments/architecture-family-screen-v1-2026-12-03/REPORT.md` for the first one-seed matched-budget screen and its limits.

The experimental checkpoint schema records each architecture ID and full configuration, with strict state loading, analytic-versus-instantiated parameter checks, and reference-forward verification. These experimental models remain training and evaluation artifacts; new native loaders and inference kernels require architecture-specific designs and qualification before TempleOS can consume their checkpoints.

A separate HolyC executable-knowledge pilot induces two keyed integer procedures from synthetic examples, emits them as generated HolyC source, and checks them in a fresh Aiwnios process with held-out inputs and exact-key routing ablations. It remains isolated from the neural architecture and checkpoint schemas. See `experiments/holyc-executable-knowledge-pilot-2026-12-03/REPORT.md` and ADR-0001. The pilot does not verify native TempleOS persistence or general intelligence.

The three-seed robustness follow-up found lower CPython validation NLL for diagonal-low-rank recurrence than for the Transformer control, but its median training time was 3.29× higher. The predeclared promotion gate failed; architecture-1 remains the established control. Because the candidate was selected using the same validation split, the result is not independent confirmation. See ADR-0002 and `experiments/architecture-confirmation-v1-2026-12-03/REPORT.md`.

The separate v2 experimental API screened four additional graphs—standard LSTM recurrence, dilated causal depthwise convolution, local attention with completed-chunk summary tokens, and differentiable key/value memory—against full-attention, window-16, and two-layer GRU controls. Exact parameter counts, 20-update/20,480-position metrics, resource measurements, and resumable checkpoint hashes are in `experiments/architecture-family-screen-v2-2026-12-03/REPORT.md`. Each candidate missed its predeclared threshold on the shared validation split. These host experiments do not change the established architecture-1 control, the v1 checkpoint loader, or the original TempleOS inference boundary.

## Runtime boundary

Aiwnios is a development runtime. Only execution in an unmodified original TempleOS environment can pass the native compatibility gate.

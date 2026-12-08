# TERI architecture discovery matrix — objective: 50 distinct graphs

**Canonical workspace:** repository root  
**Scope:** specialized TempleOS/HolyC/DolDoc research; TERI is not intended to substitute for OpenAI models or services. Benchmarking against TempleOS-specific implementations is in scope.  
**Status:** 19 distinct configurations implemented and trained once; 31 candidates remain unimplemented. No candidate is promoted.

## Counting rule

A configuration counts only when its causal state update, temporal mixing, routing, weight representation, or execution graph differs. Random seeds, parameter counts, hidden widths, context sizes, and optimizer changes do not add architecture configurations. Every future proposal has a falsifiable hypothesis and an explicit matched control. Candidate designs are not implementation or result claims.

## Completed configurations

Configurations A01–A15 used a 172,544-parameter target (observed 167,184–177,104), 20 updates, 20,480 input positions, seed 20261203, and the reviewed CPython train/validation split; see [`architecture-family-screen-v1`](../architecture-family-screen-v1-2026-12-03/REPORT.md). A17, A21, A31, and A34 were then screened at the same target and token/update budget with seed 20261204, alongside fresh causal Transformer, window-16 Transformer, and two-layer GRU controls; exact counts, timings, hashes, and limits are in [`architecture-family-screen-v2`](../architecture-family-screen-v2-2026-12-03/REPORT.md). These are one-seed screens on the same validation split. All four new hypotheses missed their predeclared thresholds, and no architecture has been promoted.

| ID | Implemented graph | Falsifiable hypothesis | Matched control | State |
|---|---|---|---|---|
| A01 | Full causal single-block transformer | Full attention is the reference loss/resource point for the screen. | — | trained, 1 seed |
| A02 | Sliding-window causal transformer | Restricting each query to recent keys can retain short-code fit while reducing attention work. | A01 at the same token/update budget | trained, 1 seed |
| A03 | Grouped-query attention transformer | Sharing KV heads can lower model-state size with similar short-run loss. | A01 | trained, 1 seed |
| A04 | Positive-feature causal linear attention | Prefix-state attention can fit the split without a quadratic attention score matrix. | A01 | trained, 1 seed |
| A05 | Top-k indexed retrieval attention | Selecting a small set of past keys changes the fit/cost tradeoff; current implementation still scores all keys before top-k. | A01 | trained, 1 seed |
| A06 | Two-layer GRU sequence model | Gated recurrent state can fit the code split with parameter-matched sequential computation. | A01 | trained, 1 seed |
| A07 | GRU plus local attention and MLP | Recurrent state plus a local attention path can improve fit over either component alone. | A06 and A02 | trained, 1 seed |
| A08 | Shared transformer block recursively applied | Reusing one block for multiple updates can reduce unique weights while preserving useful computation. | A01 | trained, 1 seed |
| A09 | Shared block with low-rank correction | A low-rank correction can recover capacity lost through block sharing. | A08 | trained, 1 seed |
| A10 | Low-rank channel layers with causal convolution | Direct low-rank layers can train from initialization without dense weight reconstruction. | A01 and post-training compression of A01 | trained, 1 seed |
| A11 | Diagonal-plus-low-rank gated recurrence | Structured recurrent state can fit the small split with fewer stored parameters than dense recurrence. | A06 | trained, 1 seed |
| A12 | Block-structured query/output projections | Block-restricted projections can reduce representation size while retaining useful attention behavior. | A01 | trained, 1 seed |
| A13 | Static dictionary-basis channel layers | A learned static basis can represent useful channel maps with compact coefficients. | A10 | trained, 1 seed |
| A14 | Top-2 sparse expert dispatch | Conditional expert dispatch can allocate different computations to token positions; no speed benefit is assumed. | A01 and dense all-expert evaluation | trained, 1 seed |
| A15 | Diagonal-plus-low-rank recurrence with local attention | Gating between recurrent state and local attention can improve fit over either component alone. | A11 and A02 | trained, 1 seed |
| A17 | Standard gated LSTM cell | Validation NLL is within 0.05 of the two-layer GRU control; any longer-context benefit remains unmeasured. | A06 | screened, 1 seed; threshold missed |
| A21 | Exponentially dilated causal convolution stack | A causal 125-position receptive field improves validation NLL by at least 0.05 over window-16 attention. | A02 | screened, 1 seed; threshold missed |
| A31 | Local attention plus compressed global summary tokens | Completed-chunk summary reads improve validation NLL by at least 0.05 over a local window without future-chunk leakage. | A02 | screened, 1 seed; threshold missed |
| A34 | Persistent key/value memory with differentiable query reads | Per-sequence differentiable memory improves overall validation NLL by at least 0.05 over local attention; repeated-pattern slice remains unmeasured. | A02 | screened, 1 seed; overall-NLL threshold missed |

## Candidate configurations still to implement

| ID | Distinct computation graph | Falsifiable hypothesis | Matched control | State |
|---|---|---|---|---|
| A16 | Elman tanh recurrence with explicit input/state projections | A minimal dense state transition can reach similar short-context loss with less overhead than a GRU. | A06 | proposed |
| A18 | Projected LSTM with low-dimensional recurrent output | Recurrent projection reduces state/optimizer memory at matched total parameters without a large loss penalty. | A17 | proposed |
| A19 | Simple recurrent unit with elementwise highway state | Elementwise state updates preserve useful recurrence while reducing sequential matrix operations. | A06 | proposed |
| A20 | Causal convolution-only sequence model | A finite causal convolution can learn local source syntax without recurrent or attention state. | A01 | proposed |
| A22 | Depthwise-separable temporal convolution plus pointwise channel mixing | Separating temporal and channel mixing reduces trained storage and compute at comparable fit. | A20 and dense causal convolution | proposed |
| A23 | Gated linear-unit causal convolution | A learned multiplicative gate improves code-token prediction over an otherwise matched convolution. | A20 | proposed |
| A24 | Causal token-mixing MLP with triangular temporal weights | Explicit causal token mixing can match a small transformer on short code contexts. | A01 | proposed |
| A25 | Gated causal MLP mixer | A multiplicative token/channel gate improves fit over an additive MLP mixer. | A24 | proposed |
| A26 | Fixed diagonal state-space transition | A diagonal state transition carries useful long-range information at lower cost than dense recurrence. | A16 and A11 | proposed |
| A27 | Input-selective diagonal state-space transition | Input-dependent transition gates improve retention/forgetting over a fixed diagonal transition. | A26 | proposed |
| A28 | Low-rank state-space transition matrix | A low-rank transition captures cross-channel state interactions better than a diagonal transition at matched storage. | A26 | proposed |
| A29 | Random-feature kernel linear attention | Random positive features approximate attention with lower context-growth cost than exact softmax attention. | A04 and A01 | proposed |
| A30 | Chunked linear attention with explicit state handoff | Chunking reduces training memory while preserving cross-chunk context through carried prefix state. | A04 | proposed |
| A32 | Learned hash-bucket retrieval attention | Learned content buckets retain useful retrieved context with less candidate selection work than full-score top-k. | A05 | proposed |
| A33 | Product-key memory attention | Factorized key lookup reaches retrieval quality with a smaller search cost than a flat key table. | A05 | proposed |
| A35 | Learned explicit n-gram embedding features | Short exact token-pattern features improve local syntax prediction over the byte transformer alone. | A01 | proposed |
| A36 | Hashed sparse n-gram features | Hashing reduces memory for explicit n-gram features while retaining comparable feature utility. | A35 | proposed |
| A37 | N-gram feature stream fused with GRU state | Combining exact local patterns and recurrent state improves fit over either alone. | A35 and A06 | proposed |
| A38 | Quasi-recurrent convolutional gate with pooled state | Convolutional gates reduce serial recurrent steps while retaining a usable state summary. | A06 | proposed |
| A39 | Event-gated recurrent update with explicit skip state | Updating state only on selected tokens reduces recurrent work without losing key syntax dependencies. | A06 | proposed |
| A40 | Adaptive-computation-time shared recurrent block | Learned halting allocates more iterations only to difficult positions at a fixed average compute budget. | A08 with fixed repeats | proposed |
| A41 | Input-conditioned recursive block depth | A learned depth gate improves loss/compute tradeoff over fixed recursive depth. | A08 | proposed |
| A42 | Recurrent attention with gated memory summary | A compact recurrent summary plus local attention improves longer-range fit over A07. | A07 | proposed |
| A43 | Tensor-train factorized channel projection | Tensor-train factors reduce direct parameter storage while retaining trainable channel interactions. | A10 | proposed |
| A44 | Kronecker-factorized channel projection | Kronecker structure offers a better storage/fit tradeoff than a same-budget low-rank map. | A10 | proposed |
| A45 | Circulant/Toeplitz channel projection | Shift-shared weights reduce representation size with acceptable loss on local code patterns. | A12 | proposed |
| A46 | Butterfly-factorized channel mixing | Structured butterfly products retain expressive channel mixing with fewer parameters than dense maps. | A12 | proposed |
| A47 | Block-sparse causal attention | Sparse block routing reduces attention work while preserving dependencies in contiguous code spans. | A01 and A02 | proposed |
| A48 | Hierarchical top-1 modular router | Two-stage routing can reduce expert activation while retaining or improving fit over flat top-2 routing. | A14 | proposed |
| A49 | Input-conditioned dictionary coefficients | Dynamic basis selection improves fit over a static dictionary at matched stored basis size. | A13 | proposed |
| A50 | Neural model with a whitelisted executable-procedure layer | Exact verified procedures improve task correctness on supported operations over neural-only output without arbitrary code execution. | Neural-only, procedure-only, and retrieval-assisted controls | proposed |

## Promotion and completion gates

- Every future row must preserve its stated graph identity and have a construction/parameter accounting record before training.
- Initial screening may use one seed; any candidate promoted for a stronger claim needs at least three seeds and a source-cleared task-based validation set.
- Run separate matched-parameter/token/update, matched-wall-time, and matched-serialized-storage comparisons. Include optimizer, gradient, runtime-state, and serialization costs.
- Do not access sealed final-evaluation data during implementation or tuning.
- Architecture checkpoint formats stay separate from TERIModel v1 until a versioned family-specific loader and verified native kernel exist.
- Keep prior-art citations and identify established methods versus new combinations. No candidate is counted twice because of a seed, width, context, or optimizer change.

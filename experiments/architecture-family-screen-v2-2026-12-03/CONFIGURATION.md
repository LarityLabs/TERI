# Architecture-family screen v2 — pre-registered configuration

**Campaign:** `TERI-ARCHITECTURE-FAMILY-SCREEN-V2-20261203`  
**Purpose:** Screen four untrained computational graphs before any multi-seed promotion work.  
**Status:** Configuration fixed before training; no candidate is promoted by this screen.

## Fixed training budget

- Target: 172,544 trainable parameters, with an allowed ±15% architecture-specific deviation. Exact instantiated counts must match the analytic formulas in `architecture_api_v2.py`.
- Seed: 20261204; each run starts from newly initialized parameters.
- Optimizer: AdamW, learning rate `5e-4`, weight decay `0.01`, gradient norm clip `1.0`.
- Updates: 20 per run; batch size 16; context length 64; 20,480 input positions per run.
- All runs use the same deterministic batch-start trace, cleared CPython train/validation payload hashes, and one CPU thread.
- Controls: full causal Transformer, window-16 Transformer, and the existing two-layer GRU family.
- Candidate validation losses are inspected for screening only. No candidate is promoted without at least three seeds, a separate predeclared gate, resource comparisons, and task-based validation.

## Candidate graphs and hypotheses

| Matrix ID | Experiment ID | Configuration | Parameters | Falsifiable hypothesis | Matched control |
|---|---|---|---:|---|---|
| A17 | `lstm_recurrence_v2` | Standard one-layer LSTM, width 128 | 173,440 | Validation NLL is within 0.05 of the two-layer GRU control; the separate cell state may help retain sequence information. | `gru_recurrent_control_v1` |
| A21 | `dilated_causal_depthwise_conv_v2` | Width 64, feed-forward 200, kernel 5, dilation 1/2/4/8/16 | 174,056 | The causal stack improves validation NLL by at least 0.05 over window-16 attention; theoretical receptive field 125, limited by context 64. | `transformer_sliding_window_control_v1` |
| A31 | `local_attention_summary_tokens_v2` | Two blocks, width 64, feed-forward 270, local window 16, summaries every 16 tokens | 157,596 | Completed-chunk summary attention improves validation NLL by at least 0.05 over window-16 attention without future-token leakage. | `transformer_sliding_window_control_v1` |
| A34 | `persistent_key_value_memory_v2` | Three blocks, width 64, feed-forward 160, eight learned key/value slots per block | 161,571 | Differentiable content-based memory improves validation NLL by at least 0.05 over window-16 attention. Memory resets for each sampled sequence. | `transformer_sliding_window_control_v1` |

## Data and evaluation boundary

The training source is the selected CPython 3.13.18 documentation-code tranche. Its source-level review clears the selected examples for training; learned checkpoint redistribution rights remain separately open and the checkpoints remain local, not classified as private. Only the train and validation payloads may be read. Do not resolve, stat, hash, or open the reserved final-evaluation payload.

Train payload SHA-256: `ECA507921E85F0E73AD2A948CBB24A962ED7685314DDB87E9FD61B6E3C818E17`  
Validation payload SHA-256: `72CD6BCDE31FCAB1D7675D98C11536725396EE6B7D8FF1E4B6D719EB8C9EB25F`  
Training manifest SHA-256: `FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993`

## Interpretation controls

- Record initial/final train and validation NLL, per-run time, positions per second, OS peak working set, weights-only serialization bytes, resumable checkpoint bytes, and cold-reload parity.
- The local summary path may read only mean-pooled chunks that end before the current 16-token chunk. The v2 verification checks causal-prefix invariance under future-token perturbation.
- The key/value memory state is differentiable through each sequence but resets before each sampled sequence; it is not persistent across batches/documents and does not establish continual learning.
- The A34 screen measured overall validation NLL only; it did not evaluate a repeated-token/source-symbol slice.
- These are established computation patterns under a TERI-specific comparison. No novelty, HolyC/DolDoc capability, original TempleOS execution, or model superiority is inferred from the screen.

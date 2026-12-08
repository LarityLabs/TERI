# Architecture-family screen v2 — 2026-12-03

**Status:** Four new computational families completed a matched-budget, one-seed screen against three controls. No candidate is promoted.

## Method and boundaries

All seven runs used 20 AdamW updates, batch 16, context 64, 20,480 training positions, seed 20261204, one CPU thread, and the same train/validation sampling trace. Candidate parameter counts were selected within ±15% of 172,544; exact counts are shown below. Runs began from random initialization and used no historical TERRY weights. Checkpoints save model, optimizer, RNG, update, architecture config, split hashes, and resume lineage every 5 updates.

Only the CPython documentation-code train and validation payloads were opened, using the pinned source, record, and training manifests. The source-level review clears the selected examples for training. Weight redistribution rights remain a separate artifact-specific review; these checkpoints are not classified as private. The reserved final-evaluation payload was not resolved, statted, hashed, or opened.

This is a short code-example fit screen, not a HolyC/DolDoc capability benchmark. One seed and twenty updates do not establish a reliable ranking. Candidate validation losses were inspected for this comparison, so follow-up confirmation needs new seeds and a predeclared gate; do not treat this split as an untouched final test set.

## Results

Loss deltas below are candidate minus the named control; negative values favor the candidate. `Working set` is the OS peak for each isolated worker process. Checkpoint size includes optimizer and resume state; weights-only bytes omit those fields.

| Architecture | Role | Parameters | Initial train | Final train | Initial validation | Final validation | Δ validation | Seconds | Positions/s | Peak working set | Weights bytes | Resume checkpoint bytes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `transformer_causal_control_v1` | control | 173,824 | 4.9997 | 3.7779 | 4.9712 | 3.5656 | -1.4056 | 34.952 | 586 | 294752256 | 702,241 | 2,117,208 |
| `transformer_sliding_window_control_v1` | control | 173,824 | 4.9991 | 3.8022 | 4.9700 | 3.5932 | -1.3768 | 24.123 | 849 | 294502400 | 702,241 | 2,117,272 |
| `gru_recurrent_control_v1` | control | 175,784 | 5.0276 | 3.5119 | 5.0892 | 3.3682 | -1.7210 | 19.265 | 1063 | 294121472 | 708,909 | 2,135,880 |
| `lstm_recurrence_v2` | candidate | 173,440 | 4.9908 | 3.6077 | 4.9840 | 3.4558 | -1.5282 | 15.188 | 1348 | 300572672 | 697,349 | 2,099,368 |
| `dilated_causal_depthwise_conv_v2` | candidate | 174,056 | 4.9012 | 3.7709 | 4.8716 | 3.6064 | -1.2653 | 10.259 | 1996 | 315953152 | 717,917 | 2,169,901 |
| `local_attention_summary_tokens_v2` | candidate | 157,596 | 4.9752 | 3.8908 | 4.9750 | 3.7261 | -1.2489 | 17.840 | 1148 | 296800256 | 647,745 | 1,958,541 |
| `persistent_key_value_memory_v2` | candidate | 161,571 | 4.9493 | 3.8700 | 4.9409 | 3.6968 | -1.2441 | 19.502 | 1050 | 334401536 | 669,579 | 2,026,749 |

Full Transformer control: 3.5656; window-16 Transformer control: 3.5932; two-layer GRU control: 3.3682.

## Hypothesis outcomes

### `lstm_recurrence_v2`

At matched parameters, tokens, and updates, the LSTM reaches validation NLL within 0.05 of the two-layer GRU reference; its separate cell state may retain useful sequence information.

LSTM minus GRU validation NLL: +0.0876; within the predeclared 0.05 band: False.

### `dilated_causal_depthwise_conv_v2`

A strictly causal depthwise-separable convolution stack with a 125-position theoretical receptive field improves validation NLL by at least 0.05 over the window-16 Transformer control at the same training budget.

Window-16 Transformer minus candidate validation NLL: -0.0132; the predeclared ≥0.05 improvement threshold is False.

### `local_attention_summary_tokens_v2`

Attention to completed, causally pooled summary tokens improves validation NLL by at least 0.05 over local attention alone, without using tokens from the current or future chunk.

Window-16 Transformer minus candidate validation NLL: -0.1329; the predeclared ≥0.05 improvement threshold is False.

### `persistent_key_value_memory_v2`

Differentiable content-based read/write memory improves validation NLL by at least 0.05 over local attention at the same training budget, with memory reset independently for each sampled sequence.

Window-16 Transformer minus candidate validation NLL: -0.1037; the predeclared ≥0.05 improvement threshold is False.

## Architecture semantics and limits

- `lstm_recurrence_v2` is a standard one-layer LSTM with a separate cell state; the GRU control uses the existing two-layer gated recurrent family.
- `dilated_causal_depthwise_conv_v2` uses dilation rates 1, 2, 4, 8, and 16 with kernel size 5. Its theoretical receptive field is 125 positions, capped by the 64-position context.
- `local_attention_summary_tokens_v2` combines window-16 causal attention with learned query/key/value reads over mean-pooled summaries of completed 16-token chunks. Positions cannot read a summary from their own or a later chunk; a synthetic-prefix perturbation check passed.
- `persistent_key_value_memory_v2` has learned keys and initial values, content-based differentiable reads and writes, and a recurrent state over positions. Memory resets per sampled sequence. It does not carry state between batches or documents. The screen measured overall validation NLL only; it did not measure a repeated-pattern retrieval slice.
- Controls use the version-1 Transformer and gated recurrent implementations through the new v2 checkpoint wrapper. Version-1 checkpoints and the legacy TERIModel format remain unchanged.

The family names correspond to established computation patterns; this screen does not claim the mechanisms are novel. The local-summary and memory implementations are research prototypes and have not been exported to HolyC or original TempleOS.

## Reproduction and artifacts

From the repository root, run `python experiments/architecture-family-screen-v2-2026-12-03/run_family_screen_v2.py` in the pinned Python 3.11.9 and CPU PyTorch 2.7.1 environment. The script first verifies the v2 API and parameter accounting, then runs each architecture in its own process. Completed sidecars are hash-checked and skipped; interrupted runs resume from the most recent optimizer checkpoint.

- `architecture_api_v2.py`: v2 family registry, executable reference forward paths, configuration, and analytic parameter accounting.
- `verify_api_v2.py` and `api-verification.json`: finite forward/backward, exact parameter counts, and causal-prefix perturbation checks.
- `ARTIFACT_RIGHTS.md`: source-to-checkpoint lineage and the separate open redistribution-rights disposition.
- `INDEPENDENT_AUDIT.md`: read-only Luna artifact and report review, including its recorded limits.
- `results.json`, `comparison.csv`, and each `runs/<id>/result.json`: per-run metrics, source lineage, and artifact hashes.
- `.pt` files are ignored by Git and remain local pending artifact-specific redistribution review.

This adds four distinct graph configurations to the 50-configuration objective. Repeated seeds will not count as new configurations. Three seeds and a predeclared promotion gate are required before any candidate is promoted.

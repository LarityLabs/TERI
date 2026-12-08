# Read-only Luna audit — architecture-family screen v2

**Date:** 2026-12-03  
**Scope:** Artifact and report review only; no files were changed and no training was run by the reviewer.

The Luna reviewer recomputed the SHA-256 of all seven resumable checkpoints and matched them to their run sidecars. It loaded each checkpoint with `weights_only=True` and confirmed the experiment/family ID, API/config, update 20, seed 20261204, fresh-initialization flag, no historical-weight inheritance, parameter count, train/validation hashes, common sampling-trace digest, false final-evaluation flag, and recorded byte size. All seven run sidecars matched the campaign results; CSV columns and rounded report values agreed with the underlying records.

The reviewer independently instantiated the seven configured models and matched exact analytic and instantiated parameter counts:

| Experiment | Parameters |
|---|---:|
| `transformer_causal_control_v1` | 173,824 |
| `transformer_sliding_window_control_v1` | 173,824 |
| `gru_recurrent_control_v1` | 175,784 |
| `lstm_recurrence_v2` | 173,440 |
| `dilated_causal_depthwise_conv_v2` | 174,056 |
| `local_attention_summary_tokens_v2` | 157,596 |
| `persistent_key_value_memory_v2` | 161,571 |

All four predeclared candidate thresholds failed: LSTM minus GRU was `+0.0876` NLL; the dilated convolution's improvement over window attention was `-0.0132`; the summary-token model's was `-0.1329`; and the memory model's was `-0.1037`. The A34 memory result is an overall validation score only; no repeated-pattern retrieval slice was measured. The report makes no promotion, capability, novelty, or TempleOS inference claim.

The reviewer did not resolve, stat, hash, or open `final_eval.txt`. The run sidecars and checkpoint flags declare that final evaluation was not opened. Those recorded flags alone do not constitute an OS-level trace of file access; the runner source also confines payload reads to the manifest-selected train and validation paths.

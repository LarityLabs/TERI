# Three-seed architecture confirmation — 2026-12-03

**Status:** complete; promotion rule not met.

## Method

This is a three-seed robustness follow-up to the 15-family, one-seed, 20-update screen. It compares the existing causal Transformer control with diagonal low-rank recurrence, selected after observing that screen's validation results. Each used three fresh random initializations, the same CPython training/validation manifest cleared for training, 100 AdamW updates, batch 16, context 64, and exactly 102,400 input positions. Both architectures use family-specific configurations nearest 172,544 parameters. The final-evaluation split was not opened. The promotion rule was fixed before this follow-up, but reuse of the validation split means these results are not independent confirmation.

The paired seeds use the same seed value and data-window sampler. Models were initialized from random parameters; no TERRY or earlier TERI checkpoint was inherited. Checkpoints save model, optimizer, random-generator states, and update number every 25 updates through atomic replacement, so an interrupted run can resume. Execution order alternates by seed to reduce order and warm-cache bias; the exact order is recorded in `results.json`. Timing sums per-update sampling, forward/backward, and optimizer-step intervals, excluding evaluation, Python startup, monitoring, and checkpoint serialization.

## Results

| Architecture | Parameters | Mean final train loss | Mean final validation NLL | Sample SD validation NLL | Mean Δvalidation/parameter | Mean Δvalidation/CPU-second | Mean training seconds | Median positions/s | Median sampled peak WS | Median checkpoint bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `transformer_causal_v1` | 173,824 | 2.88390 | 2.92044 | 0.02269 | 0.00001194 | 0.33919 | 6.296 | 18381 | 281.7 MiB | 2,123,797 |
| `diagonal_lowrank_recurrence_v1` | 170,512 | 2.66831 | 2.85170 | 0.02022 | 0.00001237 | 0.11086 | 19.109 | 5480 | 279.5 MiB | 2,076,237 |

### Paired seed results

| Seed | Transformer validation NLL | Structured validation NLL | Structured − Transformer | Transformer seconds | Structured seconds |
|---:|---:|---:|---:|---:|---:|
| 20261203 | 2.93536 | 2.86220 | -0.07316 | 7.905 | 20.311 |
| 20261204 | 2.89433 | 2.86450 | -0.02983 | 5.571 | 18.331 |
| 20261205 | 2.93162 | 2.82839 | -0.10323 | 5.413 | 18.686 |

The structured candidate's mean validation-NLL improvement over the Transformer control was **0.06874 nats** across paired seeds, with **3/3** seed wins. Median structured/control training-time ratio was **3.291**; median checkpoint-size ratio was **0.978**.

Promotion required at least 0.05 nats mean validation-NLL improvement, wins on all three paired seeds, no more than 1.25× median training time, and no more than 1.10× median checkpoint size. This is a screening rule, not a significance test. Passing only advances the candidate to more seeds and task-based evaluation; it does not qualify a model release.

## Evidence and limits

Per-seed losses, wall times, sampled working sets, parameter counts, checkpoint sizes and hashes are in `results.json`; resumable local checkpoints are ignored by Git. The train and validation payload hashes are recorded there. No final-evaluation payload, historical checkpoint, paid compute, original TempleOS guest, or LARI code/runtime was used.

This is a byte-tokenized CPython tutorial-code fit comparison. It does not measure HolyC/DolDoc competency, native execution, generalization beyond the fixed validation split, original TempleOS inference, or user-facing capability. Checkpoint redistribution remains subject to the separate provenance review.

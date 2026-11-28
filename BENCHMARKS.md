# Benchmarks

## TERRY v0.0.3 under Aiwnios on Windows — 2026-11-28

The run used the local Aiwnios build, the frozen FP64 little-endian `terry.bin`, and the supplied `Terry.HC` greedy-generation harness. A separate script ran three full process invocations. Each timing includes process startup, runtime boot, and 64 generated tokens.

| Measure | Result |
| --- | ---: |
| Repetitions | 3 |
| Minimum end-to-end wall time | 1.7813 s |
| Median end-to-end wall time | 1.8567 s |
| Mean end-to-end wall time | 1.8476 s |
| Maximum end-to-end wall time | 1.9050 s |
| Median rate including startup | 34.47 tokens/s |

The measurement is specific to this Aiwnios build and host. Kernel-only latency, memory peak, CPU utilization, original TempleOS speed, and prompt-processing performance were not isolated. See `experiments/m0-reproduction/aiwnios-benchmark.json` and rerun with `python benchmarks/benchmark_aiwnios_m0.py --repeats 3`.

## Historical training metric

The archive reports held-out cross-entropy `2.346084475517273` at step 1,000. The local 100-step continuation recorded `2.30957368016243` at step 1,100. The held-out split was used repeatedly during training and is not an untouched final test set; the loss change does not establish general capability.

## Clean-room v2 synthetic final-evaluation comparison — 2026-11-28

Both checkpoints were scored after training on the exact same five family-disjoint synthetic final-evaluation files, with 56,130 next-token positions, context length 64, and the ASCII-128 byte tokenizer. The clean-room model was initialized from random parameters and trained for 1,000 updates only on the 600 training and 200 validation examples. Historical TERRY weights were loaded only by the post-training evaluator.

| Checkpoint | Mean NLL (nats/token) | Mean bits/token |
| --- | ---: | ---: |
| TERI clean-room v2, step 1,000 | 1.913579 | 2.760711 |
| Historical TERRY, step 1,000 | 3.256481 | 4.698108 |

The clean-room checkpoint hash is `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93`; the historical comparison checkpoint hash is `CC6FEB44131FD265A7A0BC12217827A4876D2C5E3557160CF7CC7D9F8EFF4591`. This result shows lower next-character surprise on a small, templated synthetic set only. It is not an external benchmark, a general capability claim, or an original TempleOS result. The model's greedy output quality was not qualified. See `experiments/cleanroom-v2-2026-11-28/RESULTS.md` for training, resume, export, and Aiwnios smoke evidence.

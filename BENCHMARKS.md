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

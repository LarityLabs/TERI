# TERI Model v1 Aiwnios microbenchmark

## Scope

This isolated experiment measures three TERI runtime paths with Aiwnios on Windows: model loading, repeated `TLMForwardLast` calls, and `TLMSampleToken` calls. It does not measure the original TempleOS runtime. It does not modify the production sources or checkpoint; the run directory contains copies of the three HolyC source files and the small v1 fixture used by the prior Aiwnios generation smoke.

## Reproduce

From `D:\TERI`, run:

```powershell
python experiments\m2-inference-microbenchmark-20261128\run_microbenchmark.py
```

The runner starts Aiwnios three times with this command (absolute paths are expanded from the canonical TERI root):

```text
D:\TERI\aiwnios\worktree\Aiwnios-main\aiwnios.exe -t D:/TERI/experiments/m2-inference-microbenchmark-20261128/run -c InferenceMicrobenchmark.HC
```

It uses `D:\TERI\experiments\m2-inference-microbenchmark-20261128\run` as the working directory and prepends `D:\TERI\toolchain\msys64\mingw64\bin` to `PATH`. `run_microbenchmark.py` records each process output to `run-1.log` through `run-3.log` and writes machine-readable measurements and artifact hashes to `report.json`.

## Fixture and methods

The fixture is copied from `D:\TERI\experiments\m1-format-smoke\aiwnios-generation-run\model.teri`, not generated or trained by this benchmark. Its dimensions are vocab 128, embedding 128, context 64, feed-forward 256, 172,544 parameters, float32 weights, and 690,176 payload bytes. The prompt is the fixed 12-token sequence `85,48,32,84,101,115,116,40,41,32,123,10`.

`__GetTicksHP` is Aiwnios' Windows `QueryPerformanceCounter` wrapper converted to integer microseconds. Each process checks 1,000 back-to-back timer pairs, times 12 model loads (freeing the model after each timed load), warms forward once and times 25 same-input forwards, and times a batch of 200 sampler calls. The forward interval contains the repeated `TLMForwardLast` calls, per-call success checks, and loop control; logit comparison and checksum calculation happen after the timer stops, using the final output. The sampling interval contains the repeated `TLMSampleToken` calls, per-call success checks, and loop control; returned token IDs are stored, then bounds-checked and summed after the timer stops. Sampling is also replayed with seed 77 to check deterministic parity. All three runs must print `MICROBENCH_PASS`; the runner also verifies exit status and required measurement lines.

## Results

Three independent process runs passed. Across them:

| Operation | Repetitions per process | Observed mean per call |
| --- | ---: | ---: |
| Load, including file read, payload SHA-256, float32 conversion, and allocations | 12 | 32.1–33.7 ms |
| Forward, 12-token prompt, after one warmup | 25 | 1.265–1.349 ms |
| Sampling, top-k 8 / top-p 0.9 / temperature 0.8 | 200 | 43–45 µs |

Timer checks found 947–962 of 1,000 immediate pairs equal in each of the three runs, with a maximum observed delta of 1 µs. The API therefore has 1 µs integer resolution in these runs. The forward and load intervals are well above that granularity; the sampling result is a batch average and its full batch takes several milliseconds. No claim below 1 µs is supported. The runner computes the timer-resolution limitation in `report.json` dynamically from all three runs.

Correctness/parity markers were consistent across runs: the fixture loaded with the dimensions above; repeated forward logits had max absolute difference `0.0` from the warmup output and checksum `-4066.024627573`; repeated sampling with seed 77 returned token 9; all timed samples stayed within the vocabulary; all processes exited 0. The per-run values, full logs, and hashes are in `report.json` and `run-*.log`.

## Limitations

- These are local Aiwnios-on-Windows measurements, not original TempleOS timings.
- The fixture is small and synthetic test data, and only one 12-token forward shape and one sampling configuration were measured.
- Load time includes file I/O, SHA-256 verification, float32-to-float64 conversion, and allocation; it excludes Aiwnios startup and boot.
- Sampling reports a 200-call aggregate divided by 200, not individually timed calls. Timer readings are integer microseconds.
- No production-scale throughput, memory peak, concurrency, or model quality claim is made.
- Aiwnios emits existing header mismatch and missing `T:/Headers.HH` / `God` startup diagnostics in these logs; the benchmark itself completes and emits its pass marker in each run.

## Provenance and integrity

The run source files were copied from `D:\TERI\templeos\src\TLMSha256.HC`, `TLMModelV1.HC`, and `TLMGeneration.HC`. The fixture was copied from the path above. `HCRT2.BIN` and `Registry.HC.Z` are isolated copies from the same earlier Aiwnios generation-smoke run. The executable is the canonical rebuild at `D:\TERI\aiwnios\worktree\Aiwnios-main\aiwnios.exe`.

SHA-256 hashes for the executable, fixture, copied runtime files, benchmark source, runner, and each log are recorded in `report.json`. No checkpoint or dataset was added to Git by this experiment.

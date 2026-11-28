# TERI

TERI is an independently trained language-model research project for original TempleOS. Its target inference engine is TempleLM, implemented in HolyC.

## Current state

The sole canonical TERI workspace is `D:\TERI`, an independent Larity Labs project. Its only Git remote is `https://github.com/LarityLabs/TERI.git`. The preserved migration source at `D:\Lari-workspace\TERI` is not an active workspace and must not be used for TERI work.

The TERRY v0.0.3 archive is preserved under `baseline/`; its extracted file hashes match the migration manifest. A dedicated MSYS2 toolchain was installed under `toolchain/`, SDL 2.32.4 was built from the supplied source archive, and the supplied Aiwnios source was compiled in an isolated working tree.

The baseline HolyC program has now run under the local Aiwnios build. An independent verifier matched all 64 generated token IDs and all 128 first-step logits against the archived Python reference (maximum absolute logit error `2.6424943850855698e-6`). Greedy generation still collapses to whitespace. A three-run end-to-end timing measured a median `1.857 s` for startup, boot, and 64 generated tokens (`34.47` tokens/s including startup). This is Aiwnios-on-Windows evidence, not original TempleOS evidence. See `STATUS.md` for current gate status and `experiments/m0-reproduction/` for bounded result summaries. The exact inputs and full local run artifacts are not included in this repository.

## TERIModel v1 and native runtime slice

The new `TERIModel` v1 container records architecture and tokenizer codes, dimensions, dtype, parameter count, payload size, and payload SHA-256. Python packing/verification and a HolyC reader support FP32 and FP64. HolyC inference matched the preserved baseline and an independent small dynamic-dimension fixture. Bounded generation supports deterministic seeded sampling, top-k, top-p, repetition penalty, and stop tokens; byte-tokenizer and malformed-input checks also pass under Aiwnios. These results do not qualify original TempleOS. A configuration-driven CPU-first training and resume path now passes a small generated-data mechanics smoke and exports a verified TERIModel; no language capability is established. The interactive app and original TempleOS validation remain open, and the baseline model still emits whitespace after the prompt.

Details: `MODEL_FORMAT.md`, `templeos/src/`, `templeos/tests/`, and `experiments/m1-format-smoke/`. Run the local Python checks with:

```powershell
python -m unittest discover -s tests -v
```

## Preserved inputs

- Local baselines, corpus files, model weights, TempleOS images, third-party source archives, and build toolchains are intentionally excluded from this public repository. They remain in the canonical `D:\TERI` workspace.
- The supplied TERRY v0.0.3 archive has no license file, and the historical source corpus has not received a file-level redistribution review. Neither is included here.
- The Aiwnios archive is identified as BSD 3-Clause, but bundled examples, tools, and assets still need a source-level audit. The SDL source is also retained locally with its license notice; neither dependency is vendored here.
- TERI source and model artifacts have no project license selected. This repository makes the authored source visible but does not grant a license to reuse it. See `LICENSES.md` and `DATASET.md` for the recorded limits.

## Reproduction

The exact local tool versions, build commands, and known compiler diagnostics are recorded in the workspace's `toolchain/BUILD_RECORD.md` and `toolchain/environment.json`; the toolchain and preserved inputs are not checked in. Reproducing historical baseline runs requires obtaining and reviewing those local-only inputs first. The verifier source is in `evaluation/compare_m0.py`.

The checker verifies a provided capture and hashed artifacts. It cannot attest which process produced a historical text log or prove from a runtime byte-count message alone which exact weight bytes were read. Current bounded results and open limitations are summarized in `STATUS.md`, `BENCHMARKS.md`, and `TEMPLEOS_COMPATIBILITY.md`.

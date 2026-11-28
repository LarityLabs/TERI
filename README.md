# TERI

<p align="center">
  <img src="assets/terry-a-davis.png" alt="ASCII-art portrait of Terry A. Davis" width="640">
</p>
<p align="center"><em>In memory of Terry A. Davis (1969–2018). Thank you for the curiosity and imagination you shared with the world. May the spirit of building from first principles continue to inspire the work that follows.</em></p>

TERI is an independently trained language-model research project for original TempleOS. Its target inference engine is TempleLM, implemented in HolyC.

## Current state

TERI is an independent Larity Labs research project. Clone this repository into any directory to work on the public source.

Historical archives, datasets, model weights, TempleOS images, third-party source archives, and build toolchains are not included in this public repository while their provenance and redistribution paths are reviewed. Public research summaries distinguish results that were reproduced from results that still depend on excluded inputs.

The baseline HolyC program has now run under the local Aiwnios build. An independent verifier matched all 64 generated token IDs and all 128 first-step logits against the archived Python reference (maximum absolute logit error `2.6424943850855698e-6`). Greedy generation still collapses to whitespace. A three-run end-to-end timing measured a median `1.857 s` for startup, boot, and 64 generated tokens (`34.47` tokens/s including startup). This is Aiwnios-on-Windows evidence, not original TempleOS evidence. See `STATUS.md` for current gate status and `experiments/m0-reproduction/` for bounded result summaries. The exact inputs and full run artifacts are not included in this repository.

## TERIModel v1 and native runtime slice

The new `TERIModel` v1 container records architecture and tokenizer codes, dimensions, dtype, parameter count, payload size, and payload SHA-256. Python packing/verification and a HolyC reader support FP32 and FP64. HolyC inference matched the preserved baseline and an independent small dynamic-dimension fixture. Bounded generation supports deterministic seeded sampling, top-k, top-p, repetition penalty, and stop tokens; byte-tokenizer and malformed-input checks also pass under Aiwnios. These results do not qualify original TempleOS. A configuration-driven CPU-first training and resume path now passes a small generated-data mechanics smoke and exports a verified TERIModel; no language capability is established. The interactive app and original TempleOS validation remain open, and the baseline model still emits whitespace after the prompt.

Details: `MODEL_FORMAT.md`, `templeos/src/`, `templeos/tests/`, and `experiments/m1-format-smoke/`. Run the local Python checks with:

```powershell
python -m unittest discover -s tests -v
```

## Preserved inputs

- Historical baselines, corpus files, model weights, TempleOS images, third-party source archives, and build toolchains are excluded from this public repository. Their rights and public acquisition or preparation paths are tracked separately; this README does not publish machine-specific storage locations.
- The supplied TERRY v0.0.3 archive has no license file, and the historical source corpus has not received a file-level redistribution review. Neither is included here.
- The Aiwnios archive is identified as BSD 3-Clause, but bundled examples, tools, and assets still need a source-level audit. The supplied SDL source archive includes its license notice; neither dependency is vendored here.
- Original TERI software authored and owned by Larity Labs is licensed under Apache License 2.0. Project documentation is licensed under CC BY 4.0. Model artifacts and research data are licensed separately when their provenance and distribution rights are established; these project licenses do not relicense third-party material. See `LICENSES.md` and `DATASET.md`.

## Reproduction

The public verifier source is in `evaluation/compare_m0.py`. Reproducing historical baseline runs still requires the relevant source archives, datasets, and toolchain versions; public acquisition and preparation steps are documented only where redistribution terms permit.

The checker verifies a provided capture and hashed artifacts. It cannot attest which process produced a historical text log or prove from a runtime byte-count message alone which exact weight bytes were read. Current bounded results and open limitations are summarized in `STATUS.md`, `BENCHMARKS.md`, and `TEMPLEOS_COMPATIBILITY.md`.

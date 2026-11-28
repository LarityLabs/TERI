# TERI

<p align="center">
  <img src="assets/terry-a-davis.png" alt="ASCII-art portrait of Terry A. Davis" width="640">
</p>
<p align="center"><em>In memory of Terry A. Davis (1969–2018). Thank you for the curiosity and imagination you shared with the world. May the spirit of building from first principles continue to inspire the work that follows.</em></p>

TERI is an independently trained language-model research project for original TempleOS. Its target inference engine is TempleLM, implemented in HolyC. TERI is a focused, free and open project. **TERI will never compete with any other AI model.** It is not an alternative or substitute for general AI models or services.

TERI is an open-source, open-weight research project. Its goal is to make source, model weights, training and fine-tuning tools, and reproducible research independently usable and modifiable. TERI will not require accounts, cloud services, hosted inference, activation servers, or remote kill switches. Release artifacts will retain their own provenance and license records; unresolved rights in historical artifacts do not determine the release status of a separately built clean-room model.

## Current state

TERI is an independent Larity Labs research project. Clone this repository into any directory to work on the public source.

Some historical archives, datasets, weights, TempleOS images, third-party source archives, and build toolchains are not included in this source repository while their provenance and redistribution paths are reviewed. This is an artifact-specific review, not a decision to keep TERI weights private: the project is developing an independently trained, rights-cleared model distribution. Public research summaries distinguish reproduced results from results that still depend on excluded inputs.

The baseline HolyC program has now run under the local Aiwnios build. An independent verifier matched all 64 generated token IDs and all 128 first-step logits against the archived Python reference (maximum absolute logit error `2.6424943850855698e-6`). Greedy generation still collapses to whitespace. A three-run end-to-end timing measured a median `1.857 s` for startup, boot, and 64 generated tokens (`34.47` tokens/s including startup). This is Aiwnios-on-Windows evidence, not original TempleOS evidence. See `STATUS.md` for current gate status and `experiments/m0-reproduction/` for bounded result summaries. The exact inputs and full run artifacts are not included in this repository.

## TERIModel v1 and native runtime slice

The new `TERIModel` v1 container records architecture and tokenizer codes, dimensions, dtype, parameter count, payload size, and payload SHA-256. Python packing/verification and a HolyC reader support FP32 and FP64. HolyC inference matched the preserved baseline and an independent small dynamic-dimension fixture. Bounded generation supports deterministic seeded sampling, top-k, top-p, repetition penalty, and stop tokens; byte-tokenizer and malformed-input checks also pass under Aiwnios. These results do not qualify original TempleOS. The CPU-first trainer now has a clean-room v2 run from random initialization and a verified one-step resume; the resulting model loads through the HolyC chat path under Aiwnios. Its small synthetic evaluation is only a bounded character-level result, not evidence of broad language capability. Original TempleOS model loading and inference remain unverified. Tokenizer code 1 is implemented in Python and HolyC; it is an ASCII-128 byte encoding, not a learned or subword tokenizer.

## Clean-room model preview

TERI clean-room v2 was trained from scratch on 1,000 AI-assisted synthetic examples across general language, mathematics, Python, HolyC, and DolDoc. Training used 600 examples, validation used 200, and a separate family-disjoint set of 200 examples was opened only after training. The 172,544-parameter model completed 1,000 CPU updates and resumed successfully from step 1,000 to 1,001. Its model export passed format and checkpoint-payload verification, then loaded and generated a bounded reply through the HolyC TempleLM chat function under Aiwnios.

On 56,130 next-token positions from that synthetic final-evaluation split, clean-room v2 recorded 1.9136 nats/token; the historical TERRY checkpoint recorded 3.2565 on the same strings. This comparison shows better fit to these generated templates only. It does not establish general language, reasoning, mathematics, or programming capability. The artifact, data, exact checksums, and limitations are in the [clean-room v2 results](experiments/cleanroom-v2-2026-11-28/RESULTS.md) and its linked versioned release.

Details: `MODEL_FORMAT.md`, `templeos/src/`, `templeos/tests/`, and `experiments/m1-format-smoke/`. Run the local Python checks with:

```powershell
python -m unittest discover -s tests -v
```

## Preserved inputs

- Historical baselines, corpus files, model weights, TempleOS images, third-party source archives, and build toolchains are excluded from this public repository. Their rights and public acquisition or preparation paths are tracked separately; this README does not publish machine-specific storage locations.
- The supplied TERRY v0.0.3 archive has no license file. Its 558-file historical corpus has received a hash-bound, source-level rights triage, but its ZIP has no recorded upstream commit and the mixed per-file lineage remains unresolved; neither is included here.
- The Aiwnios archive has a BSD 3-Clause root notice, alongside community content with separate license and provenance cases. The source-level findings and limits are in `LICENSES.md`; Aiwnios is not vendored here. The supplied SDL source archive includes its license notice and is also not vendored.
- Original TERI software authored and owned by Larity Labs is licensed under Apache License 2.0. Project documentation is licensed under CC BY 4.0. The project aims to release original model weights and checkpoints under Apache 2.0 when provenance and distribution rights are established, and original research data under CC0 where appropriate. These licenses do not relicense third-party material. See `GOVERNANCE.md`, `LICENSES.md`, and `DATASET.md`.

## Reproduction

The public verifier source is in `evaluation/compare_m0.py`. Reproducing historical baseline runs still requires the relevant source archives, datasets, and toolchain versions; public acquisition and preparation steps are documented only where redistribution terms permit.

The checker verifies a provided capture and hashed artifacts. It cannot attest which process produced a historical text log or prove from a runtime byte-count message alone which exact weight bytes were read. Current bounded results and open limitations are summarized in `STATUS.md`, `BENCHMARKS.md`, and `TEMPLEOS_COMPATIBILITY.md`.

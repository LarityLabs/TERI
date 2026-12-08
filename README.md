# TERI

<p align="center">
  <img src="assets/terry-a-davis.png" alt="ASCII-art portrait of Terry A. Davis" width="640">
</p>
<p align="center"><em>AI-assisted ASCII tribute recreated by Larity Labs from Terry A. Davis's 2017 public-domain self-portrait.</em></p>
<p align="center"><em>In memory of Terry A. Davis (1969–2018). Thank you for the curiosity and imagination you shared with the world. May the spirit of building from first principles continue to inspire the work that follows.</em></p>

TERI is an independent, free and open research project dedicated to the memory of Terry A. Davis. Its objective is to develop a capable, resource-efficient, fully native HolyC intelligence system for original TempleOS, including original work on neural architectures, compressed computation, executable intelligence, incremental learning, and HolyC/DolDoc specialization. Comparative benchmarking against other projects and models is explicitly encouraged as part of the research. These comparisons are technical and research-focused; TERI remains an independent implementation with an open-source and open-weight mission.

TERI is an open-source, open-weight research project. Its goal is to make source, model weights, training and fine-tuning tools, and reproducible research independently usable and modifiable. TERI will not require accounts, cloud services, hosted inference, activation servers, or remote kill switches. Release artifacts will retain their own provenance and license records; unresolved rights in historical artifacts do not determine the release status of a separately built clean-room model.

## Current state

TERI is an independent Larity Labs research project. Clone this repository into any directory to work on the public source.

The current research campaign expands the native TempleOS objective across runtime compatibility, compressed-domain computation, architecture discovery, executable knowledge, incremental learning, and a rights-documented HolyC/DolDoc corpus. The campaign will compare approaches at controlled data and compute budgets and report unsuccessful experiments as well as successful ones. See `ROADMAP.md` and `STATUS.md` for the current evidence and gates.

Some historical archives, datasets, weights, TempleOS images, third-party source archives, and build toolchains are not included in this source repository while their provenance and redistribution paths are reviewed. This is an artifact-specific review, not a decision to keep TERI weights private: the project is developing an independently trained, rights-cleared model distribution. Public research summaries distinguish reproduced results from results that still depend on excluded inputs.

The baseline HolyC program has now run under the local Aiwnios build. An independent verifier matched all 64 generated token IDs and all 128 first-step logits against the archived Python reference (maximum absolute logit error `2.6424943850855698e-6`). Greedy generation still collapses to whitespace. A three-run end-to-end timing measured a median `1.857 s` for startup, boot, and 64 generated tokens (`34.47` tokens/s including startup). This is Aiwnios-on-Windows evidence, not original TempleOS evidence. See `STATUS.md` for current gate status and `experiments/m0-reproduction/` for bounded result summaries. The exact inputs and full run artifacts are not included in this repository.

## TERIModel v1 and native runtime slice

The new `TERIModel` v1 container records architecture and tokenizer codes, dimensions, dtype, parameter count, payload size, and payload SHA-256. Python packing/verification and a HolyC reader support FP32 and FP64. HolyC inference matched the preserved baseline and an independent small dynamic-dimension fixture. Bounded generation supports deterministic seeded sampling, top-k, top-p, repetition penalty, and stop tokens; byte-tokenizer and malformed-input checks also pass under Aiwnios. The CPU-first trainer has a clean-room v2 run from random initialization and a verified one-step resume; its model loads through the HolyC chat path under Aiwnios. The small synthetic evaluation is only a bounded character-level result, not evidence of broad language capability. Original TempleOS v5.03 has since loaded a clean-room TERI model, completed one deterministic forward pass, generated five tokens greedily, and decoded the bytes in bounded fixtures. This verifies a narrow native inference path, not useful general capability, native training, or checkpoint persistence. See [TempleOS compatibility](TEMPLEOS_COMPATIBILITY.md) and the linked [forward-pass](experiments/original-templeos-model-forward-v1-2026-12-03/REPORT.md), [generation](experiments/original-templeos-model-generation-v1-2026-12-03/REPORT.md), and [decode](experiments/original-templeos-generation-decode-v1-2026-12-03/REPORT.md) reports. Tokenizer code 1 is implemented in Python and HolyC; it is an ASCII-128 byte encoding, not a learned or subword tokenizer.

## Clean-room model preview

TERI clean-room v2 was trained from scratch on 1,000 AI-assisted synthetic examples across general language, mathematics, Python, HolyC, and DolDoc. Training used 600 examples, validation used 200, and a separate family-disjoint set of 200 examples was opened only after training. The 172,544-parameter model completed 1,000 CPU updates and resumed successfully from step 1,000 to 1,001. Its model export passed format and checkpoint-payload verification, then loaded and generated a bounded reply through the HolyC TempleLM chat function under Aiwnios.

On 56,130 next-token positions from that synthetic final-evaluation split, clean-room v2 recorded 1.9136 nats/token; the historical TERRY checkpoint recorded 3.2565 on the same strings. This comparison shows better fit to these generated templates only. It does not establish general language, reasoning, mathematics, or programming capability. Metrics, manifest digests, and limitations are in the [clean-room v2 results](experiments/cleanroom-v2-2026-11-28/RESULTS.md) and its linked versioned release. The current-use hold keeps the corpus payload and generation materials out of this repository pending rights review.

**Training-scope update (2026-12-03):** TERI is specialized to TempleOS/HolyC/DolDoc research and is not intended to substitute for OpenAI models or services. Technical comparisons with TempleOS-specific projects are in scope. The earlier synthetic-v2 data-use review still requires source-rights, provenance, and applicable-account-terms review; the project’s intended use alone does not clear a corpus. See `research/cleanroom-source-rights-current-2026-11-28/SCOPE_REASSESSMENT_2026-12-03.md`.

A separate clean-room run trained a fresh random-init model on a small, source-reviewed CPython tutorial-code tranche. Its 22-record final split totals just 390 bytes (326 scored byte positions); the narrow comparison and small-data overfit signal are in the [CPython experiment results](experiments/cleanroom-cpython-v1-2026-11-29/RESULTS.md). The weights are not part of this repository or a public release while artifact-level licensing review is completed. This experiment does not alter TERI's open-weight goal or establish general, TempleOS, or HolyC capability.

A controlled 100-step continuation of the released clean-room v2 checkpoint resumed from step 1,000 without using historical TERRY data or weights. On a new, self-authored 1,926-byte probe, next-byte NLL worsened by 1.47% overall and in all five domains. The candidate was not promoted; the public step-1,000 release remains unchanged. See the [continuation report](experiments/cleanroom-v2-continued-2026-11-29/RESULTS.md) and its [independent review](experiments/cleanroom-v2-continued-2026-11-29/INDEPENDENT_REVIEW.md).

An eight-prompt generation probe through Aiwnios returned bounded outputs but met 0 of 14 prompt-specific expected-property checks. This narrow result reinforces that the current release is an experimental baseline, not useful general or TempleOS intelligence. It does not establish original TempleOS compatibility; see the [generation probe](experiments/cleanroom-generation-probe-20261129/REPORT.md).

Details: `MODEL_FORMAT.md`, `templeos/src/`, `templeos/tests/`, and `experiments/m1-format-smoke/`. Run the local Python checks with:

```powershell
python -m unittest discover -s tests -v
```

## Preserved inputs

- Large historical archives, uncleared corpus payloads, model weights, TempleOS images, third-party source archives, and build toolchains are excluded from this source repository. Their rights and public acquisition or preparation paths are tracked separately; this README does not publish machine-specific storage locations. Small, reviewed original data may be included with an explicit manifest and license.
- A TERI-authored clean-room tranche of 120 HolyC and DolDoc examples has no declared external material and is dedicated to CC0 to the extent Larity Labs holds applicable rights. Its family-disjoint splits, record hashes, deterministic generator, and validation limits are documented in the [dataset README](research/cleanroom-synthetic-holyc-dolldoc-2026-11-29/README.md) and [data license](research/cleanroom-synthetic-holyc-dolldoc-2026-11-29/LICENSE-DATA.md). The examples have not been validated in Aiwnios or original TempleOS and are not evidence of model capability.
- The supplied TERRY v0.0.3 archive has no license file. Its 558-file historical corpus has received a hash-bound, source-level rights triage, but its ZIP has no recorded upstream commit and the mixed per-file lineage remains unresolved; neither is included here.
- The Aiwnios archive has a BSD 3-Clause root notice, alongside community content with separate license and provenance cases. The source-level findings and limits are in `LICENSES.md`; Aiwnios is not vendored here. The supplied SDL source archive includes its license notice and is also not vendored.
- Original TERI software authored and owned by Larity Labs is licensed under Apache License 2.0. Project documentation is licensed under CC BY 4.0. The project aims to release original model weights and checkpoints under Apache 2.0 when provenance and distribution rights are established, and original research data under CC0 where appropriate. These licenses do not relicense third-party material. See `GOVERNANCE.md`, `LICENSES.md`, and `DATASET.md`.

## Reproduction

The public verifier source is in `evaluation/compare_m0.py`. Reproducing historical baseline runs still requires the relevant source archives, datasets, and toolchain versions; public acquisition and preparation steps are documented only where redistribution terms permit.

The checker verifies a provided capture and hashed artifacts. It cannot attest which process produced a historical text log or prove from a runtime byte-count message alone which exact weight bytes were read. Current bounded results and open limitations are summarized in `STATUS.md`, `BENCHMARKS.md`, and `TEMPLEOS_COMPATIBILITY.md`.

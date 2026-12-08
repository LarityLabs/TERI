# Artifact rights review: CPython clean-room v1

**Date:** 2026-11-29  
**Scope:** Local training checkpoint and TERIModel export from `.\experiments\cleanroom-cpython-v1-2026-11-29`. This is a bounded evidence review, not legal advice or a legal determination. No historical archive content was reviewed.

## Findings

### (a) Rights to input records

The source tranche report pins CPython documentation tag `v3.13.18`, its peeled commit, six upstream file hashes, and the preserved `Doc/license.rst` notice. The official Python 3.13.18 licensing page states that documentation examples, recipes, and other code have been dual-licensed under PSF License 2.0 and Zero-Clause BSD since Python 3.8.6; its Zero-Clause BSD grant permits use, copying, modification, and distribution without fee and states no attribution condition. The project review selected Zero-Clause BSD for the extracted code-only examples, while retaining full RST files separately under PSF documentation terms. The training manifest marks train and validation as `cleared_for_training`; final evaluation is `evaluation_only`.

This supports the recorded basis for using these specific extracted records in training. It does not prove authorship of every expression, clear unrelated CPython material, or decide rights in trained artifacts. See [source tranche report](../cleanroom-source-tranche-cpython-2026-11-29/SOURCE_TRANCHE_REPORT.md), [training manifest](../../datasets/cleanroom-teri-cpython-v1/training_manifest.json), and [official Python licensing page](https://docs.python.org/3.13/license.html).

### (b) Whether training is clean-room

The record supports calling the **training run** fresh and clean-room relative to the identified legacy checkpoints: config seed `20261129`, 1,000 CPU updates, and a trainer that seeds the model before construction. The trainer reads only train and validation payloads for gradient updates; its `final_eval` manifest branch records metadata without reading those payload bytes. The fresh checkpoint metadata reported in the experiment record is bound to the CPython training-manifest SHA-256 below, begins at step zero, and declares no resume source. The experiment report says it did not initialize from historical TERRY or clean-room v2 weights.

There is an important scope qualification: the **post-training comparison evaluator** is not isolated from prior checkpoints. `evaluation/compare_cpython_baselines.py` explicitly loads a v2 checkpoint and a local historical TERRY comparison checkpoint to score them alongside the fresh model. The saved evaluation JSON labels the historical checkpoint comparison-only and says it was not used for training or publication. I did not load or inspect that checkpoint or any historical archive contents. This evaluation-time comparison does not, on the recorded code path, alter the trained checkpoint, but the broad phrase “did not load” should be understood as a training-lineage claim, not a claim that no historical checkpoint was ever loaded during the experiment workflow.

Relevant records: [experiment results](../../experiments/cleanroom-cpython-v1-2026-11-29/RESULTS.md), [trainer](../../tools/teri_training.py), [comparison entrypoint](../../evaluation/compare_cpython_baselines.py), and [comparison scorer](../../evaluation/compare_cleanroom_to_historical.py). The independent checkpoint metadata deserialization was not repeated in this review because the currently selected Python environment does not have PyTorch installed; I relied on the saved results/export records and independently recomputed file hashes.

### (c) Weight/checkpoint redistribution

The local checkpoint and export are byte-identified and the exporter reports an exact payload match and valid TERIModel header/integrity. These facts establish artifact identity and format integrity, not a distribution license. The CPython code-example grant supports use of the source records; the inspected grant does not expressly resolve copyrightability, protectable expression in model parameters, substantial similarity or memorization in outputs, or what license may be attached to these trained artifacts. A fresh initialization and small, file-family-separated corpus reduce some lineage concerns but do not answer those artifact-specific questions. No conclusion that weights are unencumbered, derivative, non-derivative, Apache-2.0-compatible, or otherwise redistributable follows from this evidence alone.

**Disposition:** artifact redistribution remains **unresolved**. Keep the current decision not to publicly distribute or apply a license until the evidence gate below is completed. This is a temporary review status, not a determination that release is prohibited.

## Exact identities reviewed

SHA-256 values are uppercase hexadecimal. Hashes identify bytes only; they do not establish rights or semantic provenance.

| Item | SHA-256 |
|---|---|
| CPython trainer manifest (`datasets/cleanroom-teri-cpython-v1/training_manifest.json`) | `FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993` |
| CPython source manifest (as recorded in trainer manifest) | `E6E85BA0557C44C0B4C1F6AC7D006BF278D46805A555A31B8370DA64B67E5E55` |
| CPython source records JSONL (as recorded in source report) | `0517D55EA9E6E27A520AE48426A29016B73E59EA71AB69F63332819379B4C79B` |
| Preserved CPython `Doc/license.rst` notice | `952AC05720D7F1DCB63589B35EB0931B1442EB250230A4AD31198EDDF0AD6ABC` |
| Experiment config | `5FF68D91F5D7AF63596EABEAEAD9451841DCF8E0D94B992A7BB574BFCCE42587` |
| Fresh checkpoint `checkpoint-1000.pt` | `3EE329680820B81389A0963DED4B4F32C5693E33724F9FD471D5E85098175B94` |
| TERIModel export `exports/TERI-cpython-v1.teri` | `225ED18AD835CCBE908BBF2CE31EE0C5FD44E4B4A44024921D7E8D426BF483E0` |
| TERIModel packed parameter payload (export metadata) | `B1899023F65580544BA7A9D6B31570D3D559DB75FC05D649F42853170C87EE0C` |
| Export verification record | `tools/teri_model.py verify` reported `verified`, matching dimensions, 172,544 parameters, and exact checkpoint payload |
| Final evaluation record | `7336FCF8B3B3CB195D8E61526EA9A8E5396BB8A242891B4F8F32DFF5457B1A4A` |
| Trainer source | `2F090868EBE0D6750B23141E4A77AF8744A4872CB3F33E071081EDB0BF9E5874` |
| Exporter/verifier source | `50AD62FCC857B4F65F95FF33A70F56F2E967BDC371F27255EAB3A04C3212008A` |
| Comparison entrypoint source | `C9BEF7BCE42B7AEB5C8CEF7B1715AEFBE84C323D1A5F2F91DE2F8700140BAD2D` |
| Comparison scorer source | `16BE5750277AF609E0605D2ADD8F70AD95DABD78EC8B9FF2C8BAFF59FF37E56F` |
| Source-tranche report | `7DD5F1530ED630558BADD99BE52AA149FFE0513DD3B153F09247317427867505` |

Checkpoint and export SHA-256 values were recomputed from the local files during this review and match the saved report. Export metadata records 80 header bytes, 690,176 payload bytes, FP32 binary32 little-endian, tokenizer code 1, architecture code 1, and 172,544 parameters.

## Evidence checklist to close the artifact gate

1. Preserve this exact checkpoint, export, config, manifest, and source-lineage snapshot; recompute hashes at the proposed release candidate and bind the review to those hashes.
2. Capture and review the complete run provenance, including the checkpoint's serialized `starting_step`, manifest binding, resume field, environment, exact command, and all input paths. Resolve the evaluator scope note above in the release record so “clean-room” describes training and does not imply that comparison tooling never read a legacy checkpoint.
3. Conduct a documented output/artifact review for source-like memorization or substantial similarity against the 277 selected records and relevant upstream examples, retaining procedures, sampled outputs, thresholds, exceptions, and negative findings. The current source report's within-tranche near-duplicate scan is not this artifact-output review.
4. Obtain an artifact-specific rights assessment of whether these learned parameter bytes and any model outputs carry protectable source expression, whether any source license conditions apply to a proposed model distribution, and what license terms TERI may grant. Preserve the analysis and assumptions; do not infer an answer from the training-data license alone.
5. Confirm that the proposed package contains no retained full RST source files or other material with separate terms unless their notices and distribution basis are reviewed. Keep CPython/PSF notices and provenance with any source material actually redistributed.
6. Approve a public model license and package only after the preceding evidence supports it and the result remains consistent with TERI's permanent open-source/open-weight scope. Until then, report the gate as unresolved rather than implying approval.

## Review limits and conflicting evidence

- This is a repository-evidence review, not a jurisdiction-specific legal opinion; no legal certainty is claimed.
- The small corpus and one run do not establish absence of memorization or guarantee that no recognizable expression appears in outputs.
- The source review explicitly says individual snippet authorship was not audited and limits its scope to extracted tutorial code.
- The evaluator's historical comparison checkpoint has unresolved corpus provenance. Its role is recorded only as a post-training local comparison; its contents and identity are intentionally omitted here.
- No license was applied, and no artifact was published or copied.

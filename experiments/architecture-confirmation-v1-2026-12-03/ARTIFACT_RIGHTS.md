# Architecture confirmation checkpoint provenance and rights

**Review date:** 2026-12-03  
**Status:** Training-source rights reviewed; checkpoint redistribution rights remain a separate open review. These model artifacts are not classified as private.

## Training-source lineage

The six checkpoints in this experiment were trained from random initialization using only the cleared train and validation splits of `teri-cpython-docs-code-v1`. The source is CPython documentation tag `v3.13.18`, commit `0d4bd512fc429e3d4eacdd113c975e161f21644d`, tag object `c4aea32388690378deb747cd4afe01e3253f0696`. The prepared corpus contains 224 training records (8,572 bytes) and 31 validation records (2,774 bytes); 22 final-evaluation records (390 bytes) remain reserved and were not opened by these runs.

The record ledger binds retained code snippets to source file paths, line numbers, source-file hashes, split, and snippet hashes. Preparation used six CPython tutorial RST source files. It extracted code examples and doctests, discarded interpreter output and surrounding prose, normalized records, and retained only standalone ASCII Python syntax. The selected examples carry the CPython documentation's dual license: PSF License Version 2 and Zero-Clause BSD. The prepared data review selects Zero-Clause BSD for those covered code examples. The complete retained RST files and full `Doc/license.rst` notice remain separately identified under the PSF documentation terms. Individual snippet authors were not audited separately; the source's published license terms are the rights basis recorded for training.

Evidence digests:

- Training manifest: `FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993`
- Source corpus manifest: `E6E85BA0557C44C0B4C1F6AC7D006BF278D46805A555A31B8370DA64B67E5E55`
- Source record ledger: `0517D55EA9E6E27A520AE48426A29016B73E59EA71AB69F63332819379B4C79B`
- Preserved CPython license notice: `952AC05720D7F1DCB63589B35EB0931B1442EB250230A4AD31198EDDF0AD6ABC`
- Official license page for this documentation release: <https://docs.python.org/3.13/license.html>

## Model artifact lineage

Each checkpoint contains architecture configuration, model parameters, optimizer state, random-generator state, update number, initial training and validation measurements, and lineage metadata. The training code does not place source records or token batches inside checkpoint files. The checkpoints do contain learned parameters, so the absence of raw text from the file is not a determination about memorization, derivation, or redistribution rights.

All runs used 100 AdamW updates from new random parameters, 102,400 input positions, CPU-only PyTorch 2.7.1, and the same pinned train/validation hashes. None inherited historical TERRY weights or used synthetic-v2 data. The clean-run sidecars and checkpoint files record the exact hashes and the no-final-evaluation boundary.

| Architecture | Seed | Checkpoint bytes | SHA-256 |
|---|---:|---:|---|
| `transformer_causal_v1` | 20261203 | 2,123,797 | `45BF59770B9E741DB8CAB9179A1032D84A88FCE68CA65C866F485AFB85051BD0` |
| `transformer_causal_v1` | 20261204 | 2,123,797 | `6BFAC02A30CA2E52A3094CC49C69EB6DB26EC501D159D4AE790D0669E3F3489B` |
| `transformer_causal_v1` | 20261205 | 2,123,797 | `7D25BBD17BD4D10AE004CF0CF96382E06B42855F7F7D0196E5155B64CEF0E04F` |
| `diagonal_lowrank_recurrence_v1` | 20261203 | 2,076,237 | `EE5A55B45CA1577637E9D490CF8D2A61C5D92564F944E8BF3691CA2F2FAEE095` |
| `diagonal_lowrank_recurrence_v1` | 20261204 | 2,076,237 | `51F7B70F81ECA2FA00EE955EDB33AF552A89FFB61510CD8AF61CF6D2C6F409B7` |
| `diagonal_lowrank_recurrence_v1` | 20261205 | 2,076,237 | `1F7CD23DA38FCA8C073DDCC069226253DD9D34E0E8A99A2ED62C6E2938AA646F` |

## Distribution disposition

The CPython source review clears the selected examples for training and permits copying, modifying, and distributing the example code under Zero-Clause BSD. It does not itself assign Apache-2.0 to the trained model weights. The source corpus manifest already records `trained_model_weights_rights` as a separate review item. This review preserves that distinction and does not reclassify the weights as private.

The six artifacts remain local experimental checkpoints while a weight-specific distribution review is completed. That review should assess exact-source reproduction and extraction risk, the checkpoint's relationship to the permissively licensed examples, and the intended attribution/notice bundle. If distribution rights are established, TERI may apply Apache License 2.0 to Larity Labs-owned weights while retaining the CPython source license notice, record ledger, and provenance. No third-party license is being changed by this report.

This is a source and artifact provenance record, not legal advice or a claim that the models reproduce or do not reproduce any training snippet. The structured candidate's resource gate also failed; see `REPORT.md` and ADR-0002. These research results and rights findings are independent of whether a candidate is promoted.

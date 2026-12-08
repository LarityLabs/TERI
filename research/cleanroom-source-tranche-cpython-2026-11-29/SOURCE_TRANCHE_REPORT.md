# Source-backed CPython corpus tranche

**Date:** 2026-11-29  
**Workspace:** repository root  
**Disposition:** Prepared a small, non-AI-generated programming tranche. Project review finds the extracted code records eligible for training under Zero-Clause BSD. The retained full documentation source files remain separately identified under PSF-2.0. A 1,000-step random-initialized experiment and local TERIModel export have since completed; see [experiment results](../../experiments/cleanroom-cpython-v1-2026-11-29/RESULTS.md). This source review does not determine trained-weight licensing. No public model release is made by this report.

## Source and rights basis

The source is the **CPython documentation at tag `v3.13.18`**, peeled to commit `0d4bd512fc429e3d4eacdd113c975e161f21644d`. GitHub's tag reference object is `c4aea32388690378deb747cd4afe01e3253f0696`. The acquisition script checks both IDs before retrieving files.

The [official Python 3.13 license page](https://docs.python.org/3.13/license.html) says documentation examples, recipes, and other code are dual-licensed under PSF License Version 2 and Zero-Clause BSD starting with Python 3.8.6. This tranche selects the Zero-Clause BSD grant for code examples in the documentation. That grant permits use, copying, modification, and distribution with or without fee and has no attribution condition. The original license notice is preserved at `datasets/cleanroom-teri-cpython-v1/notices/CPython-Doc-license-v3.13.18.rst`; provenance and attribution data remain attached in the manifest even though Zero-Clause BSD does not require attribution.

Only Python code input from doctest prompts and explicit Python `code`/`code-block` directives in five official tutorial files is included. Interpreter output and all surrounding RST prose are excluded. The selected files and their exact raw hashes are:

| Upstream file at tag `v3.13.18` | Bytes | SHA-256 |
|---|---:|---|
| `Doc/license.rst` | 58,181 | `952ac05720d7f1dcb63589b35eb0931b1442eb250230a4ad31198eddf0ad6abc` |
| `Doc/tutorial/controlflow.rst` | 40,713 | `f0358f400e6535f69a0644ca3e12a6647a7f9ab73bf05641e2eaffab0e77d30c` |
| `Doc/tutorial/datastructures.rst` | 25,448 | `f4ad72009ad81a1995e2e3912bee60d4ab64d89090bb782a94d13f486155b15c` |
| `Doc/tutorial/classes.rst` | 37,035 | `11b17c6582aba43dbf3972b8e1646c4dd2eaa42cd77f164edfb21ca2cd40bbc9` |
| `Doc/tutorial/errors.rst` | 24,278 | `a0d9178d1db75ea5353332db356b95528250af68991343a077a39f19ea3ee93f` |
| `Doc/tutorial/modules.rst` | 25,017 | `acae97e5bf4e6393c903ac452c55c610cb1992c150a150785b9aadc87b9a420b` |

These bytes came from exact-version URLs under `raw.githubusercontent.com/python/cpython/v3.13.18/`. The source file and raw download hashes are also recorded in the generated manifest. An automated marker scan found no copyright, license, or adaptation markers inside the selected code records. The source is nevertheless held for root review of the specific extracted block scope. This scan does not prove authorship of every expression.

Jurisdiction note: the tranche relies on an express published software license, not a public-domain claim. The report records the upstream license and does not make a separate jurisdiction-specific conclusion about model weights.

## Generated files and fixed splits

Training payloads and fetched source files are in the ignored `datasets/cleanroom-teri-cpython-v1/` folder. Scripts, this report, and the rights metadata are under this research directory. No generated payload was written into Git-tracked source paths.

| Split | Source-file families | Records | Payload bytes | SHA-256 |
|---|---|---:|---:|---|
| `train` | `controlflow`, `datastructures`, `classes` | 224 | 8,572 | `eca507921e85f0e73ad2a948cbb24a962ed7685314ddb87e9fd61b6e3c818e17` |
| `validation` | `errors` | 31 | 2,774 | `72cd6bcde31fcab1d7675d98c11536725396ee6b7d8ff1e4b6d719eb8c9eb25f` |
| `final_eval` | `modules` | 22 | 390 | `a0ebd878a9db749a1e346a0cf2a710777ba99cdc3ebd25524e35216cc5cadb72` |

The split is fixed by whole documentation-file family, so a family appears in one split only. The generator removes records with token-set Jaccard similarity at or above `0.80`, prioritizing `final_eval`, then `validation`, then `train`; 38 exact/near-duplicate blocks were excluded and recorded without embedding their source text in the exclusion ledger. Three non-ASCII or non-standalone examples were also excluded. Each retained record has source path, source line range, raw source-file hash, release, split/family, normalized text hash, and license basis in `records.jsonl`.

The payload bytes are ASCII, UTF-8 source normalization uses LF line endings, and every retained record parses as standalone Python syntax. Syntax parsing is not execution or semantic correctness validation. The tranche is intentionally small and covers only Python tutorial code. The current preparation run used Python 3.13.2; the exact interpreter string is recorded in the ignored corpus manifest.

## Project rights review

On 2026-11-29, the project accepted the extracted tutorial code records for training under the documented Zero-Clause BSD grant. An independent review resolved the pinned CPython tag object and commit, reconstructed every one of the 277 retained records from its source path and line range, matched the resulting record and split hashes, and found no retained prose, interpreter output, or explicit copyright/license/adaptation marker. The official Python license page states that documentation examples, recipes, and other code are dual-licensed under PSF-2.0 and Zero-Clause BSD beginning with Python 3.8.6; this source is CPython 3.13.18.

The ignored dataset folder also contains the complete selected tutorial RST files and `Doc/license.rst`, which are documentation source material and remain separately attributed to the PSF-2.0 documentation license. The selected Zero-Clause BSD code-only basis does not replace that basis for the full RST files. Preserve the corresponding notices if those source files are redistributed. This bounded marker review does not establish authorship of every expression or clear unrelated CPython material.

The 277 extracted code records are marked `cleared_for_training` in the dataset manifest. The 22-record `modules` split remained untouched by training and was used only in the post-training evaluation documented in the experiment results. A fresh model was trained on this tranche; this review does not establish a license for model weights or checkpoints.

## Reconciliation against prior reports/manifests

- The 2026-11-28 [source rights report](../cleanroom-source-rights-current-2026-11-28/RIGHTS_REPORT.md) (SHA-256 `bd67bd66fb74c1b40348c84cf475919f9f5e1a9f1371101f3fccf3ac2ab505f7`), [candidate manifest](../clean-room-data-sources-2026-11-28/CANDIDATE_CORPUS_MANIFEST.csv) (SHA-256 `3eb2c05cd809b1bbb46d35e884c590600bf3af890f8d2c3e38b82f99a621b864`), and rights ledger (SHA-256 `0988fdfcea8a2c484651907bd815afe328b8d54638abf5ea812d42f18245fe39`) identify Python documentation code as a candidate and require a pinned revision plus file-level extraction review. This tranche resolves that candidate to the exact CPython tag, official dual-license notice, six raw file hashes, and explicit code-only scope. The older reports remain historical snapshots and were not overwritten.
- The unchanged v2 corpus passed `python research/cleanroom-synthetic-slice-v2-2026-11-28/verify_v2.py`: 1,000 ASCII records, split and record hashes, math/Python checks, Aiwnios HolyC/DolDoc checks, and the near-duplicate gate all passed. Its manifest SHA-256 at reconciliation was `0da228c512ab63ac798abc8721998ee16d844e9e74959d9175dde13faa91c5f6`. This source tranche does not depend on v2-generated text and does not modify it.
- Following project rights review, the source manifest SHA-256 is `E6E85BA0557C44C0B4C1F6AC7D006BF278D46805A555A31B8370DA64B67E5E55`; the records JSONL SHA-256 is `0517D55EA9E6E27A520AE48426A29016B73E59EA71AB69F63332819379B4C79B`; and the trainer-schema manifest SHA-256 is `FE5D6B9DBDDCAD8E88B3B207E68300C165F0B8CFD063CDB91AFCBE02D6912993`. The source verifier checks output hashes, training/validation status, the evaluation-only status, and bindings from the trainer manifest back to the source manifest, records ledger, notice, and split payloads.

## Reproduction

From the repository root, after confirming the official [license page](https://docs.python.org/3.13/license.html) and the exact [tagged documentation source](https://github.com/python/cpython/tree/v3.13.18/Doc):

```powershell
python research/cleanroom-source-tranche-cpython-2026-11-29/acquire_prepare_cpython.py
python research/cleanroom-source-tranche-cpython-2026-11-29/verify_cpython_tranche.py
```

The acquisition script checks the Git tag object and peeled commit, fetches only the six named upstream files, and refuses any raw SHA-256 mismatch. The independent verifier is offline and checks the saved exact source bytes and resulting dataset. The acquisition script requires internet access to resolve the official GitHub tag and fetch the pinned raw files; no paid account or service is used.

## Remaining review

- The trained model and checkpoint rights need a separate artifact-level review; this source-tranche decision does not preassign a license to weights.
- The source contains Python documentation examples; examples may not be unique, and some idiomatic expressions may recur in other public material. The split similarity audit only addresses overlap within this tranche.
- No LOC prose was included. The source selection is intentionally limited to CPython code because the current LOC online text asset/revision/page boundaries were not pinned in this intake.
- One local training run and a verified local export have occurred; no public model release has occurred. Weight and checkpoint rights remain a separate artifact-level review.

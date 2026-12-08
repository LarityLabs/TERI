# WordNet language/mathematics source tranche

**Date:** 2026-11-29  
**Workspace:** repository root only  
**Dataset:** `teri-wordnet-language-math-v1`  
**Disposition:** source records prepared and locally verified for the stated TERI clean-room training scope; no model training, tuning, checkpoint creation, or publication was performed.

## Source and rights basis

The source is Princeton University's **WordNet Release 3.0**, acquired from the official source URL:

`https://wordnetcode.princeton.edu/3.0/WordNet-3.0.tar.gz`

The 11,537,239-byte archive SHA-256 is:

`640db279c949a88f61f851dd54ebbb22d003f8b90b85267042ef85a3781d3a52`

The official license page is `https://wordnet.princeton.edu/license-and-commercial-use`. The exact archive `LICENSE` is retained at `datasets/cleanroom-teri-wordnet-v1/notices/WORDNET-LICENSE.txt` (1,625 bytes; SHA-256 `7731175a77952e259390b496fab905e57118b8d19ad3a8383c67eee724ff443f`). The notice grants use, copying, modification, and distribution of the software/database and documentation for any purpose without fee or royalty, subject to preserving the copyright notice, disclaimer, and license on copies and not using Princeton's name in advertising/publicity. The records retain Princeton ownership/provenance; this source-level determination does not assign a license to trained weights.

This is a source-level license reading, not legal advice. The license itself disclaims warranties and does not guarantee absence of third-party rights. The bounded intake therefore excludes source notice/comment lines, malformed records, lines with explicit copyright/license/adaptation/third-party markers, and retains no WordNet software or documentation prose in the payload. The full notice remains available for any redistribution of the source-derived records.

## Exact source files and extraction boundary

The preparation script extracts these exact archive members under `WordNet-3.0/dict/` and records their byte hashes in `datasets/cleanroom-teri-wordnet-v1/manifest.json`:

| Member | Bytes | SHA-256 |
|---|---:|---|
| `lexnames` | 803 | `4767e2a1c6e68c1a93aa6b7c4ef7ebe9a815b50d7d5aac2788696f2cf3633bf1` |
| `data.noun` | 15,300,280 | `489f145e0f68877c0be5bd0eb4117adaaac52f38f6204eb8d85dbe2158b614cc` |
| `data.verb` | 2,772,517 | `7fff397e93b4fb152fdaee116747cf1c40d7badedccb4b63f5503e8e962d9102` |
| `data.adj` | 3,155,426 | `f24b635368be441501c9b8001e9271fd3b30b203f00d91e332979e6f8fe35646` |
| `data.adv` | 516,696 | `e66dbbda0e0359e41b7f225bff71dd0c263dc7c66c1b61abc9ba334973d92979` |

Each selected record maps to one complete source line, preserving `source_path`, one-based `source_line`, `source_byte_start`, `source_byte_end`, source-line SHA-256, and source-file SHA-256. The transformed payload is the source synset's lemmas (underscores changed to spaces) followed by an em dash and the original gloss, with normalized UTF-8 LF output. No source line is concatenated with another, and no generated answer text is added.

## Bounded corpus and splits

The parser scanned 117,620 candidate synset records and retained 1,160 bounded records after deterministic exact transformed-text deduplication and per-split/domain quotas. The split is by whole WordNet lexicographer family, never by record:

| Split | General-language | Mathematics | Total |
|---|---:|---:|---:|
| `train` | 600 | 200 | 800 |
| `validation` | 120 | 60 | 180 |
| `final_eval` | 120 | 60 | 180 |

`noun.quantity` is assigned to `final_eval` and `noun.relation` to `validation` so mathematics is represented in both held-out splits; every other family uses the documented SHA-256 family rule. No family appears in more than one split. No model trainer, evaluator, or scorer has used `final_eval`; the focused verifier reads its records only to reconstruct and check provenance/integrity hashes. An independently authorized evaluation run remains a separate gate.

The mathematics label is a conservative, reproducible classifier: the lexicographer family must be one of `noun.attribute`, `noun.cognition`, `noun.number`, `noun.quantity`, `noun.relation`, `noun.shape`, `verb.change`, or `verb.stative`, and the original source line must contain one of the explicit mathematical terms in the preparation script. All other retained records are `general_language`. This is a lexical-domain slice, not a curriculum or a claim of mathematical problem-solving data.

WordNet records are lexical definitions rather than question/answer examples. Accordingly, independent expected-answer checks are **not applicable**; the verifier instead checks source-byte reconstruction, source offsets and hashes, deterministic domain classification, exact payload reconstruction, and family-disjoint splits.

## Reproduction and verification

From `._training.load_dataset`: the loader validates final-evaluation metadata, continues before any payload read for that split, and contains no optimizer activity. No training or optimizer update was run.

```powershell
python research/cleanroom-source-tranche-wordnet-2026-11-29/build_training_manifest.py
python research/cleanroom-source-tranche-wordnet-2026-11-29/verify_training_manifest.py
```

Focused verifier result: `PASS`, `train_validation_payloads_verified=true`, `final_eval_payload_read=false`, `optimizer_updates=0`. Current payload hashes are `train.txt` `CCEE9CE84EEAE2410D094EE0DA82CF04B7DCE00FF864F75C3C6A60FD8EC5F7CF` and `validation.txt` `1DEA2E100CE717244D8043199B554885478F43D88310CDC09F85125E56F5013A`; the existing final-evaluation metadata hash remains `249919A2A61733AA661E9C2B8983306DA171C57DA3C29484A7926B72EFEEFD54`.

## Remaining limitations and gates

- The WordNet license clears the selected database records subject to notice/disclaimer and trademark conditions; it does not settle trained-model or checkpoint rights.
- The archive is a WordNet 3.0 release, not a current WordNet 3.1 revision. The pinned archive hash and official URL are the acquisition identity.
- A marker scan is not an authorship or third-party-content audit. It records explicit markers only and cannot establish absence of overlap with other corpora.
- The math slice contains definitions and examples, not independently checked arithmetic problems. No expected-answer gate is claimed.
- The family split is disjoint within this tranche, but no external near-duplicate search was performed. Do not infer broad language or mathematics capability from this bounded corpus.
- The source records are marked eligible for the stated clean-room training scope; model training, tuning, weight release, and publication remain separately authorized gates.

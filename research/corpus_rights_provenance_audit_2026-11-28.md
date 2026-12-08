# TERI corpus and source rights/provenance audit

**Date:** 2026-11-28  
**Workspace:** repository root only  
**Scope:** Read-only inspection of `DATASET.md`, `DATASET_MANIFEST.json`, `RESEARCH_LOG.md`, source-intake/extraction records, preserved archives and manifest-listed files; bounded review of cited public source and rights statements. No training, corpus download, redistribution, or edits to shared status/manifests/source files were performed.

## Findings at a glance

- The historical TERRY v0.0.3 corpus can be reconstructed and checked locally from `baseline/Aiwnios-main.zip` against `baseline/TERRY-v003/manifest.json`: all **558/558** listed files match the recorded raw SHA-256 and size. The manifest covers **508 training** and **50 repeatedly used held-out** files, totaling 5,733,113 raw bytes. Its source prefix is exclusively `Aiwnios-main/`; this proves the recorded snapshot input was an Aiwnios source tree, not an inventory of an original TempleOS distribution.
- The Aiwnios archive contains 583 `.HC`/`.HH` members. The 25 absent from the manifest consist of 23 files shorter than the training script's 65-byte minimum and two long duplicate copies of the same `Demo/Apps/ZoneOut.HC` bytes. This reconciles the archive member count with the manifest; it does not establish why the unversioned archive was selected or what upstream commit it represents.
- The five-file TempleOS V5.03 kernel pilot is locally present and each file's byte size and SHA-256 match the pinned `cia-foundation/TempleOS` revision recorded in the manifest. This establishes byte identity/provenance to that pinned tree and the local ISO extraction. It does not establish full authorship/lineage or use-specific redistribution clearance.
- TempleOS-origin statements call the project public domain, while the creator-attributed credits document identifies exceptions and outside material. The five candidate filenames are not among the named exceptions, but neither filename screening nor the broad public-domain statement resolves all embedded/derived contributions. Keep both historical TERRY corpus and five-file pilot classified as not cleared for redistribution.

## Corpus reconstruction and verification

### Historical TERRY v0.0.3

The source manifest is `baseline/TERRY-v003/manifest.json` (558 records). Each record is `[archive_path, raw_sha256, split, raw_byte_count]`. The training script bundled with the frozen TERRY checkpoint independently shows the intake rule: walk sorted `.HC`/`.HH` members, SHA-256 the raw bytes, remove exact duplicate hashes, skip files shorter than `C+1` where `C=64`, assign the held-out split when `int(hash[:8],16) % 10 == 0`, and map each byte >=128 to `?` after hashing. The script writes the source manifest, so raw hashes and sizes are evidence about the source bytes before the tokenizer transform.

Recomputed totals from the source manifest:

| Recorded source area | Files |
| --- | ---: |
| `AfterEgypt/` | 15 |
| `Apps/` | 176 |
| `Community/` | 74 |
| `Demo/` | 89 |
| `Doc/` | 1 |
| `DolNet/` | 11 |
| Root-level `.HC` files (`FreshOnce`, `HomeKeyPlugIns`, `HomeKeyPlugInsFR`) | 3 |
| `Src/` | 189 |
| **Total** | **558** |

The manifest has 553 `.HC` and 5 `.HH` files. The split is 508 `train` files / 5,465,455 bytes and 50 `test` files / 267,658 bytes. Every manifest record's split agrees with the recorded hash rule. This `test` split is the same held-out set described in the project docs; the historical checkpoint was evaluated against it repeatedly, so it is not an untouched final test set. No near-duplicate audit is recorded.

An independent, in-memory comparison of the manifest against `baseline/Aiwnios-main.zip` found:

- 558 unique manifest paths; none missing from the archive.
- 558/558 exact SHA-256 matches and 558/558 exact byte-length matches.
- 25 `.HC`/`.HH` archive members not in the manifest: 23 are shorter than 65 bytes; the other two are `Demo/Games/ZoneOut.HC` and `Demo/ZoneOut.HC`, byte-identical to the manifested `Demo/Apps/ZoneOut.HC`.
- No source payload is included in `baseline/TERRY-v003.zip`; the TERRY archive has the training script and recorded manifest, while the separate Aiwnios archive supplies the corpus files.

The preserved TERRY archives at the workspace root and under `baseline/` both hash to `c90df4a66380398bb4a48d177054446151bebd7bc9060463103ad6c327aea6c5`. `baseline/Aiwnios-main.zip` hashes to `cd7def3296819e49c5e013a83342de7aa04e664ac1f54837a24d93d6ab3d2181`, matching the dataset manifest. The Aiwnios archive has a root BSD 3-Clause-style `LICENSE`, and the upstream GitHub repository currently identifies itself as BSD-3-Clause. However, the supplied archive records no upstream commit. Its `.HC`/`.HH` tree includes `Community/` and the TempleOS-derived-looking `Src/`/`Demo/` areas; the snapshot's inclusion under Aiwnios does not prove every included file is covered by one blanket license. The historical corpus is therefore provenance-verified to this archive but not license-cleared at file level.

### TempleOS V5.03 pilot candidate

The candidate comprises five files under `datasets/candidates/templeos-v5.03-kernel-pilot/`, from the `final` release of `cia-foundation/TempleOS`, pinned to `c26482bb6ad3f80106d28504ec5db3c6a360732c`:

| Original path | Bytes | SHA-256 | Local result |
| --- | ---: | --- | --- |
| `Kernel/KDataTypes.HC` | 5,693 | `a88b8218e220a3f2c19cab276a75d22db209c861a51c3645c6ef5359ffe27c80` | Match |
| `Kernel/KDate.HC` | 3,943 | `6271be9167b30d2fc96ed011ed20c2bb16a3c2918c0a27ac4035d9b9ac0edbf8` | Match |
| `Kernel/KMathA.HC` | 10,729 | `0d123c8ab3ad60be4d6c8b7a56a14ee7bd86f9f449c42dde01710f145d0560ab` | Match |
| `Kernel/KMathB.HC` | 3,078 | `c7614bd3b5d0d479f38de1ef2a7bef9551c8e716a3fa58b6e8a94b86633da094` | Match |
| `Kernel/KUtils.HC` | 6,678 | `0372304b077110f40b13883af21aa5365b57ddfcb8572e0f75cb40af5a65131a` | Match |
| **Total** | **30,121** |  | **5/5 match** |

The extraction record and manifest say the five payloads were read from the local 17,346,560-byte ISO using the pinned revision's `Linux/TOSZ.CPP`, without ASCII conversion. The ISO's local SHA-256 is `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`; its MD5 `bc0a9310776e536ad52c68df558cfdc1` and byte length match TempleOS.org's published `TOS_Distro.ISO` entry. This is a checksum/size cross-check, not a digital signature or proof that the separate retrieval and checksum domains are controlled by the creator's estate. No training used the candidate.

## Source and license evidence

1. The TempleOS site says TempleOS is free/public domain and that content related to Terry Davis and TempleOS should be considered public domain. The same site discloses that it is currently maintained by `trapexit`, rather than the original creator. This is direct public-domain guidance from the project memorial/download site, but this audit did not independently validate authority from the creator's estate or determine the legal effect of that statement for every third-party item. [TempleOS homepage](https://www.templeos.org/), [site maintenance notice](https://templeos.org/support.html), [downloads index](https://www.templeos.org/Downloads/), [published MD5 list](https://www.templeos.org/Downloads/md5sums.txt)
2. A preserved creator-attributed `Credits.DD` says Davis wrote TempleOS and calls it public domain, while naming specific exceptions or external material: the standard font from FreeDOS, the Cyrillic font taken from OrientDisplay “without permission,” Linux ATA register/command definitions, an adapted heap algorithm, an ODE algorithm adapted from *Numerical Recipes in C*, third-party pixel art, and other references/inclusions. The cited HTML is a mirror of the document, not an authenticated estate statement. The credits are evidence of exceptions and provenance leads, not a complete source-by-source inventory. [Credits.DD mirror](https://www.templeos.info/Wb/Doc/Credits.DD.HTML)
3. The GitHub `cia-foundation/TempleOS` repository calls itself a final snapshot. Its V5.03 final-update release is tagged `final` and identifies abbreviated commit `c26482b`; the project record pins the full commit. The repository page inspected for this audit lists no root license, so the rights evidence comes from TempleOS's own site and credits, with the GitHub tree serving as a provenance mirror. [TempleOS repository](https://github.com/cia-foundation/TempleOS), [release listing](https://github.com/cia-foundation/TempleOS/releases)
4. The current Aiwnios repository is identified as BSD-3-Clause and its snapshot contains a root license. This establishes that a repository-level license text exists; it does not answer whether files originally authored for TempleOS, community-submitted material, or vendored items in the historical corpus have independent terms or exceptions. [Aiwnios repository and license metadata](https://github.com/aiwnios/Aiwnios)

## What this audit establishes and does not establish

**Established locally:** exact hashes/sizes for the 558 historical corpus records against the preserved Aiwnios archive; the archive-level reconciliation of 25 excluded files; archive hashes; all five local TempleOS pilot hashes against the pinned manifest; ISO local hash and published MD5/size match; and the stated origin/pinning recorded by the project materials.

**Not established:** the exact upstream commit/date of `baseline/Aiwnios-main.zip`; a complete authorship/lineage map for the 558 historical files; file-level application of Aiwnios's BSD license or TempleOS's public-domain claim to every corpus item; absence of embedded third-party text/code or near-duplicates; an estate-authenticated legal grant; rights for a particular commercial, model-training, or redistribution use; or rights clearance of the five pilot files. The 50-file held-out set was reused and is not independent final evaluation data.

**Status recommendation:** retain the historical TERRY corpus/checkpoint as `historical_unreviewed` and `redistribution_cleared: false`; retain the five-file pilot as `locally_extracted_hash_verified_pending_rights_review` and `redistribution_cleared: false`. Do not infer training or release authorization from this report.

## Method record

- Workspace: repository root; PowerShell `7.6.9`, Python `3.13.5`.
- Read-only file/record review included `DATASET.md`, `DATASET_MANIFEST.json`, `RESEARCH_LOG.md`, `research/templeos_source_intake_2026-11-28.md`, `research/templeos_iso_pilot_extraction_2026-11-28.md`, `baseline/TERRY-v003/manifest.json`, `baseline/TERRY-v003/train.py`, `baseline/TERRY-v003/README.md`, `templeos/iso/TempleOS_v5-03.ISO.provenance.json`, and listed archives/payloads.
- Archive comparison was performed in memory with Python `zipfile` and `hashlib.sha256`; no source archive member was written or modified. Candidate hashes were recomputed directly from the five local files. No model or corpus transforms were run.
- Web review used project/source pages, not secondary legal analysis. URLs above are direct source links. Retrieval date: 2026-11-28.

## Open items for a future rights review

- Identify the exact Aiwnios revision for the preserved ZIP (or preserve a Git tree/SHA provenance reference if available) and review the 558 file records against upstream notices and source lineage.
- Separate original TempleOS-derived content from Aiwnios-authored, community-submitted, vendored, scripture/quotation, font, image, song/lyric, and other third-party material; resolve each relevant license/exception at file and embedded-content level.
- Review the five pilot files' full content and lineage against credits and identified upstream sources, then define the intended training and output/redistribution use before changing the clearance status.
- If training proceeds, keep the repeatedly used historical held-out set out of final evaluation and conduct exact plus near-duplicate review before freezing new evaluation splits.

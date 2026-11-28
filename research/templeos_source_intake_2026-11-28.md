# TERI source intake and license screen

**Date** 2026-11-28

## Scope

This review checked the supplied TERRY checkpoint, its recorded source archive, the local Aiwnios source tree, TempleOS's own download pages, and the pinned TempleOS source mirror. At the initial screening stage, five candidate files were fetched in memory from the pinned raw source URLs to measure their byte lengths and SHA-256 hashes; they were not written to disk. A same-day, separately recorded follow-up later extracted the five files from the local official-checksum-matching ISO. See `templeos_iso_pilot_extraction_2026-11-28.md`.

## Historical TERRY corpus

The preserved checkpoint archive at `baseline/TERRY-v003.zip` has SHA-256 `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`. Its `manifest.json` records 558 source files and 5,733,113 raw source bytes. All manifest paths begin with `Aiwnios-main/`. The split contains 508 training files and 5,465,455 bytes, plus 50 held-out files and 267,658 bytes. The extensions are 553 `.HC` files and 5 `.HH` files.

The matching Aiwnios archive at `baseline/Aiwnios-main.zip` has SHA-256 `CD7DEF3296819E49C5E013A83342DE7AA04E664AC1F54837A24D93D6AB3D2181`. The source archive includes a BSD 3-Clause license text and describes Aiwnios as a HolyC compiler and runtime. The source manifest records no upstream commit. The historical training evidence therefore establishes an Aiwnios snapshot as the recorded corpus source. It does not establish an inventory from an original TempleOS release or resolve the lineage of every individual file. The held-out split was repeatedly used during training and remains unsuitable as an untouched final evaluation set.

## TempleOS source and license evidence

The TempleOS homepage calls the operating system free and public domain. It also says material related to Terry Davis and TempleOS should be considered public domain. Its downloads index lists `TOS_Distro.ISO` at 17,346,560 bytes and several other original ISO images. This is useful source and rights evidence from the project's own domain. [TempleOS homepage](https://www.templeos.org/), [TempleOS downloads index](https://www.templeos.org/Downloads/)

The preserved `Credits.DD` document says Davis wrote TempleOS and describes it as public domain. It also records third-party material and adaptations, including a Cyrillic font included without permission, a heap algorithm adaptation, code based on Numerical Recipes, contributed pixel art, and text sourced from Project Gutenberg. The public-domain statement does not clear those credited items for a redistribution package. [TempleOS Credits.DD copy](https://www.templeos.info/Wb/Doc/Credits.DD.HTML)

The `cia-foundation/TempleOS` repository identifies itself as a final TempleOS snapshot and its README says the source is compressed and intended to be compiled inside TempleOS. The `final` release page identifies the V5.03 nightly final update at commit `c26482b`, whose full commit is `c26482bb6ad3f80106d28504ec5db3c6a360732c`. The repository page has no root `LICENSE` file at the inspected path. Use the original site's public-domain statement and the source credits as the licensing evidence, while retaining the mirror and exact revision as provenance. [TempleOS source repository](https://github.com/cia-foundation/TempleOS), [V5.03 final release](https://github.com/cia-foundation/TempleOS/releases/tag/final), [pinned ReadMe.TXT](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/ReadMe.TXT)

## Small pilot candidate

A narrow candidate from the pinned final source tree covers four kernel areas with five source files. The paths are not among the specific files named as third-party exceptions in `Credits.DD`. This filename screen does not prove there are no uncredited embedded snippets. At the time of this initial screen, the source payload was not present locally; the follow-up extraction below later placed the five files in the candidate directory.

| Source file | Raw bytes | SHA-256 | Coverage |
| --- | ---: | --- | --- |
| [`Kernel/KDataTypes.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KDataTypes.HC) | 5,693 | `a88b8218e220a3f2c19cab276a75d22db209c861a51c3645c6ef5359ffe27c80` | Data types |
| [`Kernel/KDate.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KDate.HC) | 3,943 | `6271be9167b30d2fc96ed011ed20c2bb16a3c2918c0a27ac4035d9b9ac0edbf8` | Date and time |
| [`Kernel/KMathA.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KMathA.HC) | 10,729 | `0d123c8ab3ad60be4d6c8b7a56a14ee7bd86f9f449c42dde01710f145d0560ab` | Mathematics |
| [`Kernel/KMathB.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KMathB.HC) | 3,078 | `c7614bd3b5d0d479f38de1ef2a7bef9551c8e716a3fa58b6e8a94b86633da094` | Mathematics |
| [`Kernel/KUtils.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KUtils.HC) | 6,678 | `0372304b077110f40b13883af21aa5365b57ddfcb8572e0f75cb40af5a65131a` | Utilities |

Measured candidate coverage is five files and 30,121 raw bytes. It is a useful small source-level pilot for code inspection and later tokenizer or compiler exercises. It does not cover conversation, general language, graphics, sound, or the broader TempleOS API surface. The initial screen found no local payload; the follow-up extraction and current status are recorded below and in `DATASET_MANIFEST.json`.

## Follow-up: local ISO extraction

The local `templeos/iso/TempleOS_v5-03.ISO` is 17,346,560 bytes with SHA-256 `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b` and MD5 `bc0a9310776e536ad52c68df558cfdc1`. Its MD5 matches the official download list's `TOS_Distro.ISO` entry. The custom RedSea filesystem was parsed read-only, and only the five selected `Kernel/*.HC.Z` members were decompressed using the `Linux/TOSZ.CPP` source at the pinned revision, without ASCII conversion. All five resulting byte lengths and SHA-256 hashes match the pinned raw GitHub manifest. The outputs are under `datasets/candidates/templeos-v5.03-kernel-pilot/`. This verifies local content identity and ISO provenance; it does not clear redistribution or establish a complete line-level source audit. No training used these files. See the [extraction record](templeos_iso_pilot_extraction_2026-11-28.md) for extents, tool details, verification, and limitations.

The official downloads index identifies the matching ISO and checksum. The five-file candidate is now locally extracted with per-file hashes verified, but full content-to-credits review and use-specific rights review remain open. Keep training, validation, and untouched final-evaluation assignments separate before any future training intake.

## AIWG workspace check

AIWG 2026.11.0 stable is installed. `aiwg init` created `.aiwg/aiwg.config`, `AIWG.md`, and `WORKSPACE.md` in the TERI workspace. The generated project configuration defaults to the Claude provider. `aiwg status --probe --json` reported `engaged: false` and a failed Claude deployment because no provider deployment was installed. The Codex CLI is detected, but the setup dry-run reported its authentication and qualification as unknown. The dry-run plan `setup-teri-7f4a9ac2` was not applied.

The bounded local `aiwg discover "dataset provenance licensing"` query completed in about 5.25 seconds and returned five dataset-related skills. It also warned that the prebuilt relationship index digest differs and used the per-root index. The top result requires the AIWG `dataset-safety` rule and a shared dataset service for governed dataset execution. No dataset service or payload operation was started. `aiwg sessions list` failed because the optional `better-sqlite3` dependency is unavailable, and `aiwg features` reports the SQLite feature missing.

No AIWG agent loop was launched. The installed Ralph handler starts a detached external process by default, and the launcher source documents that it runs with permission checks skipped. The provider is also not configured for Codex in this project. The local discovery and status checks worked, but this workspace is not qualified for a safe bounded agent loop yet.

## Intake decision

Keep the v0.0.3 corpus and weights classified as historical and redistribution-uncleared. Record the five-file TempleOS kernel set as a locally extracted, hash-verified research candidate only. Its measured scope is small and reproducible; source-lineage review, training authorization, and redistribution clearance remain pending.

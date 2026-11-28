# Original TempleOS source inventory and rights screen

**Date:** 2026-11-28

**Scope:** Every `.HC`, `.HH`, and `.DD` blob in the pinned original TempleOS source tree at `cia-foundation/TempleOS` revision `c26482bb6ad3f80106d28504ec5db3c6a360732c`. This review is separate from Aiwnios and historical TERRY. The audit itself did not train a model, copy TempleOS source payload, or build TempleOS.

## Findings

The inventory contains **639 files** from Git object data: **519 `.HC`**, **7 `.HH`**, and **113 `.DD`**. The source worktree is sparse, so the scanner reads the full pinned Git tree through `git ls-tree` and `git cat-file --batch`; it does not treat missing local checkout files as absent from the source revision. Each inventory row records source path, raw byte size, SHA-256, Git blob ID, primary source URL, and file-level evidence/status fields.

The TempleOS site and creator-attributed `Doc/Credits.DD` make broad public-domain claims. `Credits.DD` also identifies outside fonts, algorithms, data, images, text, and contributors. Those statements support a **provisional creator-PD claim** for the source family; this audit does not establish a per-file grant, authenticate the site or mirror against the creator's estate, or clear any file for training or redistribution. The pinned tree has no root `LICENSE` file. Absence of a root license is not evidence that no separate grant exists.

The machine inventory assigns these primary evidence classes:

| Inventory class | Files | Meaning |
|---|---:|---|
| `creator_pd_claim_provisional_file_lineage_unverified` | 595 | No specific Credits mapping or lexical rights/attribution lead was detected; broad creator claim remains provisional. |
| `lexical_rights_or_attribution_marker_review_required` | 19 | Terms or source-credit phrases were found; each needs contextual review. A marker is not itself a verified notice or grant. |
| `possible_third_party_text_or_music_unresolved` | 14 | Files under `Apps/Psalmody/` held for text/music source review; no assumption that every file contains third-party text. |
| `possible_third_party_lineage_unresolved` | 2 | `Kernel/BlkDev/DskATA.HC` and `DskATAId.HC`; filename is only a lead to the Credits reference to ATA definitions. |
| Named Credits path mappings | 8 | Specific files listed in the Credits mapping table below. |
| `Doc/Credits.DD` evidence document | 1 | Creator-attributed credits and rights-evidence document; not a corpus candidate. |

The classes are mutually exclusive in the generated manifest and sum to 639. The notice/attribution scan records only marker names and line numbers; it does not copy source text. It is lexical triage, so ordinary discussion can create false positives and a clean scan can miss embedded or uncredited material. The JSON also records that no specific permissive or copyleft license was verified for the individual files and that no inventory entry is TERI-authored.

## Useful HolyC and DolDoc review candidates

The best next content review targets are the language/compiler and DolDoc implementation: **64 high-priority review candidates** are labeled in the manifest under `Compiler/` and `Adam/DolDoc/`. Examples are `Compiler/Lex.HC`, `Compiler/PrsExp.HC`, `Compiler/PrsStmt.HC`, `Compiler/Asm.HC`, `Compiler/CompilerA.HH`, `Adam/DolDoc/DocChar.HC`, `DocFile.HC`, `DocLink.HC`, `DocMacro.HC`, and `DocRecalc.HC`. Their hashes, byte lengths, inline marker locations, and classifications are in `source_inventory.json` and `source_inventory.csv`.

These are source-selection priorities based on technical scope, not clearance or a finding of originality. Each remains only a **provisional creator-PD review candidate** unless its row has a hold/exclusion status. In particular, do not promote files to cleared status based only on no detected exception. Other promising documentation includes `Doc/HolyC.DD` and `Compiler/OpCodes.DD`, subject to the same file-level and embedded-text review.

## Mapped Credits exceptions and leads

| Path | Credits lead | Status / treatment |
|---|---|---|
| `Kernel/FontStd.HC` | Font attributed to FreeDOS; Credits calls it public domain | `public_domain_material_claimed`; hold for independent provenance/scope review. |
| `Kernel/FontCyrillic.HC` | Attributed to OrientDisplay; Credits says it was included without permission | `third_party_permission_unclear`; exclude pending resolution. |
| `Kernel/Mem/MAllocFree.HC` | Heap algorithm adapted from Ticketmaster work | `third_party_adaptation_unclear`; exclude pending lineage/terms review. |
| `Kernel/Compress.HC` | LZW algorithm attributed to a magazine | `third_party_source_unclear`; exclude pending lineage/terms review. |
| `Adam/AMathODE.HC` | Adaptive Runge–Kutta algorithm adapted from *Numerical Recipes in C* | `third_party_adaptation_unclear`; exclude pending review. This audit does not classify the book's terms as copyleft or otherwise. |
| `Misc/PCIDevices.DD` | Included PCI device list | `third_party_data_terms_unclear`; exclude pending provenance review. |
| `Demo/ToHtmlToTXTDemo/ToHtml.HC` | HTML helper credited to an unknown contributor | `contributor_terms_unclear`; exclude pending license review. |
| `Kernel/KMathB.HC` | Credits association with Knuth's linear-congruential generator via Wikipedia; the source file references Credits | `third_party_algorithm_lead_unresolved`; exclude pending source-lineage review. |
| `Kernel/BlkDev/DskATA.HC`, `DskATAId.HC` | Credits mention Linux-origin ATA register/command definitions and later use of a specification, with no exact path | `possible_third_party_lineage_unresolved`; filename-only lead, not a derivation finding. |
| `Apps/Psalmody/*` (14 inventory files) | Credits identify King James Bible and Webster's Dictionary from Project Gutenberg; songs/music are also a possible source area | Hold for exact text/music/file mapping. The current mapping is a directory-level lead, not proof that every file is affected. |

Other Credits leads include public-domain-photo claims for some game imagery, commissioned pixel art, an unknown HTML contribution, PC speaker and PS/2/VGA references, OSDev tips, and separately authored download scripts. The Credits document does not provide complete file boundaries for these items. They remain unresolved or out of the HolyC/DolDoc-only scope and are recorded in the machine manifest's limits. No item is called copyleft unless a file-specific copyleft license was verified; none was verified here. A mention of GPL or a license term in documentation is not treated as a license grant.

## Evidence sources and method

- [TempleOS homepage](https://www.templeos.org/) — broad public-domain statement; the same page says the site is maintained by `trapexit`, limiting what this review can claim about estate authority.
- [Pinned source tree](https://github.com/cia-foundation/TempleOS/tree/c26482bb6ad3f80106d28504ec5db3c6a360732c) and [pinned `Doc/Credits.DD`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/Credits.DD) — source provenance and creator-attributed claims/exceptions.
- `git ls-tree -r -z --format=%(objectname)%x09%(path) c26482bb6ad3f80106d28504ec5db3c6a360732c` enumerates the full commit tree; `git cat-file --batch` reads only the relevant extension blobs. SHA-256 and byte size are computed over raw Git blob bytes. The inventory builder is included for reproducibility and accepts a local clone of the pinned source repository plus an output directory.
- Reproduction command template: `python research/clean-room-templeos-2026-11-28-v2/build_inventory.py --repo <pinned TempleOS source checkout> --out <inventory output directory>`
- Recorded tools: Git 2.49.0.windows.1, Python 3.13.5. The first read triggered Git automatic packing; the inventory then completed from the same pinned commit. The worktree's source files were not edited by the inventory builder.
- No line text or source snippets are reproduced. Marker categories and line numbers exist only to support later contextual review. Hash identity proves exact snapshot bytes, not authorship or rights.

## Limits and disposition

This inventory does not identify a rights-cleared TempleOS training corpus. It does not review Git history, untracked ISO material, binaries, artwork, fonts as rendered in other formats, or every quotation, algorithm, song, scripture passage, and data table embedded in the 639 files. It does not authenticate an estate grant or decide whether the public-domain assertions apply to each work or intended use. The separate TempleOS ISO pilot record and five-file screen remain distinct provenance evidence; this broader tree inventory does not replace them.

Use the compiler/DolDoc high-priority rows to guide the next manual authorship and embedded-material review. Keep named Credits exception rows, ATA candidates, and Psalmody text/music rows held. For all other files, retain `creator_pd_claim_provisional_file_lineage_unverified`; do not treat the inventory's “candidate” label as a training or redistribution authorization.

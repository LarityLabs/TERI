# Original TempleOS source rights and provenance screen

**Date:** 2026-11-28  
**Workspace:** repository root  
**Scope:** Original TempleOS source and creator-attributed credits, assessed separately from Aiwnios and the historical TERRY corpus. Read-only inspection of the pinned `cia-foundation/TempleOS` Git tree and local TempleOS ISO/pilot; creation of this report and manifest only. No training, build, publication, source copying, or legal conclusion.

## Result

The TempleOS website and the creator-attributed `Credits.DD` document make broad public-domain claims for TempleOS, and the credits also identify outside material, adaptations, and separately contributed content. Those claims are useful evidence of the creator's stated intent; they do not, by themselves, resolve each source file's complete authorship or any embedded third-party rights. The reviewed GitHub source mirror has no root `LICENSE` in the pinned tree. The Credits document is present in that pinned tree and is attributed to Terry A. Davis, but the mirror and its commit are provenance evidence, not authentication from the creator's estate.

The five-file kernel pilot is byte-for-byte consistent with the pinned revision and with the extracted local ISO content. Four filenames are not expressly identified as exceptions in the credits, and no specific exception was found mapped to those four files in this bounded review. `Kernel/KMathB.HC` contains an explicit Credits reference and a credited linear-congruential random-number source associated in `Credits.DD` with Donald Knuth/Wikipedia. This is a third-party provenance lead, not evidence that the source text is copied verbatim or that the whole file is third-party. Keep that file out of any narrowly screened intake pending source-level resolution.

**No rights-cleared or fully clean-room TempleOS corpus is established by this screen.** A narrow four-file set is a useful next review candidate, with the creator's public-domain assertion recorded as evidence but with redistribution clearance still false. The five-file pilot as a whole remains pending review. The broader ISO and complete upstream tree were not exhaustively screened file by file. This report makes no legal conclusion about training, commercial use, or redistribution.

## Evidence and source identity

- The TempleOS homepage describes the operating system as public domain and says the domain/site is maintained by `trapexit`; that notice is not presented as an estate-authenticated statement. [TempleOS homepage](https://www.templeos.org/)
- The TempleOS downloads index lists `TOS_Distro.ISO` as 17,346,560 bytes; its MD5 list gives `bc0a9310776e536ad52c68df558cfdc1`. The local `templeos/iso/TempleOS_v5-03.ISO` has that size and MD5 and local SHA-256 `3c68ca395d0b64f779f1ffa330e2685798b17862e3c36ae4e349537fd676b40b`. The matching published MD5 supports byte identity, not publisher signature or rights ownership. [Downloads index](https://www.templeos.org/Downloads/), [published MD5 list](https://www.templeos.org/Downloads/md5sums.txt)
- The source mirror is pinned to commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` (`final`). The local source worktree is sparse; Git records 686 paths in the pinned tree, while only a subset is checked out locally. `Doc/Credits.DD`'s pinned blob is SHA-256 `58ddc8edf81ce48ef961945e52fa85f6dcac7804bfa71790e6287ed41557e9c7`. Its text attributes TempleOS to Davis and calls it public domain, then lists exceptions/leads. [Pinned source repository](https://github.com/cia-foundation/TempleOS/tree/c26482bb6ad3f80106d28504ec5db3c6a360732c), [pinned Credits.DD](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/Credits.DD)
- Local extracted files under `datasets/candidates/templeos-v5.03-kernel-pilot/` match their exact pinned source files by SHA-256 and byte length (5/5). Extraction details, ISO hash, and command/tool provenance are recorded in [`templeos_iso_pilot_extraction_2026-11-28.md`](../templeos_iso_pilot_extraction_2026-11-28.md). The ISO provides an original-distribution cross-check independent of the GitHub source mirror, but is not a full-tree rights audit.
- The historical TERRY source manifest points only to `Aiwnios-main/` paths. The Aiwnios repository's BSD notice and that archive's contents do not establish the rights of the distinct original TempleOS source set. Aiwnios/TERRY rights triage remains in [`source-rights-audit-2026-11-28`](../source-rights-audit-2026-11-28/REPORT.md) and is not imported as a license grant here.

## Pilot file screen

Statuses below describe evidence and review state, not a legal determination. “Creator public-domain claim” means the broad claim in TempleOS-origin materials is relevant; it is not a verified per-file grant. “No mapped exception found” means only that the file/path was not expressly named among the reviewed credits and the bounded local marker scan surfaced no other specific credit. It does not prove original authorship or absence of embedded third-party material.

| Original path | Bytes | SHA-256 | Evidence-based status | Third-party mapping / treatment |
|---|---:|---|---|---|
| `Kernel/KDataTypes.HC` | 5,693 | `a88b8218e220a3f2c19cab276a75d22db209c861a51c3645c6ef5359ffe27c80` | Creator public-domain claim; file-level authorship/license unverified | Not named in Credits.DD exceptions; no specific exception mapped in this bounded screen. Candidate for further review only. |
| `Kernel/KDate.HC` | 3,943 | `6271be9167b30d2fc96ed011ed20c2bb16a3c2918c0a27ac4035d9b9ac0edbf8` | Creator public-domain claim; file-level authorship/license unverified | Not named in Credits.DD exceptions; no specific exception mapped in this bounded screen. Candidate for further review only. |
| `Kernel/KMathA.HC` | 10,729 | `0d123c8ab3ad60be4d6c8b7a56a14ee7bd86f9f449c42dde01710f145d0560ab` | Creator public-domain claim; file-level authorship/license unverified | Not named in Credits.DD exceptions; no specific exception mapped in this bounded screen. Candidate for further review only. |
| `Kernel/KMathB.HC` | 3,078 | `c7614bd3b5d0d479f38de1ef2a7bef9551c8e716a3fa58b6e8a94b86633da094` | Creator public-domain claim plus identified third-party algorithm lead; file-level scope unresolved | Contains a Credits.DD cross-reference adjacent to the random-number implementation. Credits associate the generator with Donald Knuth via a Wikipedia linear-congruential-generator entry. Exclude from a narrow candidate intake until derivation/scope is resolved; do not label copyleft or public domain based on this alone. |
| `Kernel/KUtils.HC` | 6,678 | `0372304b077110f40b13883af21aa5365b57ddfcb8572e0f75cb40af5a65131a` | Creator public-domain claim; file-level authorship/license unverified | Not named in Credits.DD exceptions; no specific exception mapped in this bounded screen. Candidate for further review only. |

All five are TempleOS-origin candidates, not TERI-authored and not covered by TERI's Apache license. No permissive or copyleft grant for these specific files was identified in this review. The file-level JSON records source URLs, local and pinned hashes, classification labels, exception mapping, and review status.

## Credits exception and outside-material register

These entries are expressly identified in `Credits.DD` or in the pilot's content scan. They are included to prevent the general public-domain assertion from hiding known leads. Status names are evidence categories, not legal conclusions.

| Credits item / cited source | Evidence classification | Scope and disposition |
|---|---|---|
| `Kernel/FontStd.HC`, source attributed to FreeDOS | Third-party material; credits claim public domain | Not in pilot; retain as a separate claimed-PD item pending its own provenance check. Pinned file SHA-256 is in the JSON manifest. |
| `Kernel/FontCyrillic.HC`, attributed to OrientDisplay and stated in credits to have been included without permission | Third-party; permission unclear | Exclude from candidate corpus pending resolution. This is the author's own statement, not an independent rights finding. |
| ATA register/command definitions, first attributed to Linux then to a specification | Third-party lineage, exact file mapping and terms unclear | No precise path is given in credits; do not assume all ATA code is affected or unaffected. |
| `Kernel/Mem/MAllocFree.HC`, heap algorithm adapted from Ticketmaster work | Adapted third-party algorithm; terms and boundaries unclear | Exclude pending source-level review; exact extent is not stated. |
| `Kernel/Compress.HC`, LZW algorithm attributed to a magazine | Third-party algorithm/source lead; rights and exact implementation boundary unclear | Exclude pending source-level review. No copyleft status inferred. |
| `Adam/AMathODE.HC`, adaptive-step Runge–Kutta adapted from *Numerical Recipes in C* | Third-party adaptation; license/terms unresolved here | Exclude pending rights and boundary review. No license category inferred from the book title. |
| Game mountain and wolf images attributed to public-domain-photos.com; commissioned pixel art by Cody Rigby | Third-party images/art; source claim or commissioning terms incomplete | Outside HolyC/DolDoc code scope but relevant to any broader source/asset corpus. Do not infer rights to the commissioned artwork from the credits alone. |
| `Misc/PCIDevices.DD`, credited as an included PCI device list | Third-party data; terms/source provenance unresolved | Exclude from text corpus pending dataset provenance review. |
| HTML helper credited to an unknown contributor; `Demo/ToHtmlToTXTDemo/ToHtml.HC` cited | Third-party contribution; no specific license identified | Separate from pilot; do not assume the root creator PD claim resolves contributor's terms. |
| PC speaker code associated with Borland; PS/2 keyboard/mouse code found on the Internet; VGA information; OSDev tips | Third-party inspiration/reference or unclear source text | Credits do not give complete file paths or boundaries; no pilot path mapped in this screen. |
| Webster dictionary and King James Bible obtained from Project Gutenberg | Third-party text/data; jurisdiction/version/embedded-file boundaries not reviewed | Outside the five-file pilot; exclude from any whole-system text corpus pending exact file and text rights review. |
| Download shell scripts credited to Erik van der Karbargenbok | Separately authored contribution; terms not identified in credits | Not a candidate source file; separate license status remains unknown. |
| Linear-congruential random-number generator associated with Donald Knuth via Wikipedia | Third-party algorithm/source lead | Directly relevant to `Kernel/KMathB.HC`; exact derivation and scope remain unresolved. |
| FAT32 described as owned by Microsoft; MATLAB/MS-DOS/Windows inspiration and trademark notices | Third-party names/specification/inspiration | Not mapped as copied source in the pilot. Trademark or protocol references do not by themselves determine source-file copyright status. |

## Narrow next-corpus recommendation

For a clean-room-oriented source intake, keep all known third-party credits exceptions outside the intake until their exact file/text boundaries and terms are reviewed. Among the five local kernel files, `KMathB.HC` has a specific credited third-party lead and should be held out. The other four may be used as a **provisional review candidate**, carrying the broad creator public-domain assertion as evidence and `redistribution_cleared: false`; first obtain an authenticated/authoritative grant or complete a documented source/lineage review for the intended use. Do not describe those four as legally cleared, fully clean room, or license verified based on filename filtering.

The full HolyC/DolDoc corpus is not identified by these five files. The exact source tree snapshot and ISO hash are useful anchors, but this review did not hash/classify every source file, inspect every embedded quotation or data table, determine all contributors, or validate the TempleOS site's authority. No new source data was added to the manifest, and no source snippets are reproduced in this report.

## Reproduction notes

- Worktree: `templeos/research/interactive-compiler-include-audit-20261128T081617-1572df/source`; `git rev-parse HEAD` returned `c26482bb6ad3f80106d28504ec5db3c6a360732c`; worktree status was clean.
- Pinned Git tree size: 686 tracked paths. Worktree is sparse; absence of a file from the checked-out subset was not treated as evidence of absence from the commit.
- Exact candidate hashes and byte counts were recomputed from the local extracted pilot; pinned content identity was already independently checked in the extraction record. Exception file hashes listed in the JSON were SHA-256 of bytes returned by `git show HEAD:<path>`; no source file was written or changed.
- Primary URL checks were made 2026-11-28. The TempleOS.org page states site maintenance by trapexit; the Credits document is creator-attributed content mirrored in the pinned source repository. These facts constrain the authority that can be claimed from the sources.
- No test, training, build, or model run was performed for this audit.

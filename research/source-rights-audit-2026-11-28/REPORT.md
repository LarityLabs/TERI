# TERI source corpus and weight provenance audit

**Date:** 2026-11-28

**Scope:** Read-only rights/provenance inventory of the 558 `.HC`/`.HH` manifest inputs, exact ZIP and pinned-source comparisons, scoped license/credits notices, and local model lineage. No source snippet text is copied into the audit outputs. No archive, dataset, checkpoint, or model was changed, trained, or exported.

## Findings

The source manifest has 558 entries (508 train, 50 held-out; 5,733,113 raw bytes). Every entry's path, raw SHA-256, and byte count matches the corresponding member in `baseline/Aiwnios-main.zip` (558/558). The ZIP is 24,500,361 bytes, SHA-256 `CD7DEF3296819E49C5E013A83342DE7AA04E664AC1F54837A24D93D6AB3D2181`. The manifest itself is SHA-256 `D20277852576BACAD2892E3F4E4B9E34B1824DC125A25A87AFEBD1F64A0C60D5`.

The manifest records only a snapshot under `Aiwnios-main/`; no upstream commit/ref is recorded. The pinned TempleOS source folder has 374 files. Of manifest files, 60 have a same-relative-path candidate there: 32 are byte-equal after normalizing line endings, 28 differ, and none has a raw-byte exact SHA match. A looser basename comparison found 230 candidate files, with 51 line-ending-normalized matches and zero raw-byte exact matches; basename collisions are retained as ambiguous candidates in the ledger. 498 manifest entries have no same-path candidate. This comparison proves only those specific file comparisons; it cannot establish that unmatched code is Aiwnios-original or unrelated to TempleOS. The pinned folder is a partial tree, so absence from it is not evidence of absence from TempleOS.

The supplied Aiwnios archive contains a root BSD-3-Clause notice (member SHA-256 `C4F9E642FB174C3E3BCBC69C32CC5F73439B2F8051AF5C03476E351A56D88009`), plus a TempleOS credits document (SHA-256 `58DDC8EDF81CE48EF961945E52FA85F6DCAC7804BFA71790E6287ED41557E9C7`). I treat the repository notice as relevant permissive-license evidence, but mark its application uncertain for each file because the supplied ZIP has no source revision and includes community/TempleOS-derived material and explicit third-party exceptions. The credits document's broad public-domain statement is a claim, not a file-level grant; its exceptions require separate treatment. Nothing in this audit classifies a file or weight as automatically forbidden.

### Specific source roots and exception leads

- `Community/blazeitfgt/` (35 manifest files) has an explicit subtree `LICENSE.DD` (SHA-256 `324CE0B82C559D1CA1892CD45F875029FAECBAD137458580E8DAD18912C357AE`). It is a custom permissive grant with an unusual condition; legal review should interpret its scope/wording. The rows are classified `permissive_custom_grant`, not blanket-cleared.
- `Community/TempleCraft/TempleCraft.HC` (one file) has an explicit GPLv3 subtree license (SHA-256 `3972DC9744F6499F0F9B2DBF76696F2AE7AD8AF9B23DDE66D6AF86C9DFB36986`). It is marked copyleft; no compatibility or redistribution conclusion is made. The official project page also advertises GPL-3.0: [Wircea/TempleCraft](https://github.com/Wircea/TempleCraft).
- `Community/TOOM/` (30 files) is described in the archive README as a TempleOS port of the DOOM engine; it has no license file in the supplied subtree. The upstream [TOOM project page](https://github.com/Church-of-Templeos/TOOM) likewise describes a source port. The [id Software DOOM source repository](https://github.com/id-Software/DOOM) identifies GPL-2.0, but the present audit did not prove which TOOM lines derive from that code, so TOOM remains `no_known_license_unclear_lineage`. The TOOM README mentions Freedoom data; `.WAD`/image assets are not among the 558 `.HC`/`.HH` inputs. [Freedoom](https://github.com/freedoom/freedoom) identifies its own content as BSD-3-Clause, which does not by itself settle the status of the port's code.
- `Community/HolyIRC/` (5 files) and `Community/satania-buddy/` (one file) have no subtree notice in the supplied ZIP. The archived official [Aiwnios/EXODUS page](https://github.com/aiwnios/EXODUS) says these components live under `T:/Community` and lists a repository-level Zlib license, but no commit/copy relationship ties that source to these Aiwnios ZIP files. They are marked `unclear_lineage_no_subtree_license`; the EXODUS notice is a lead, not established per-file coverage.
- `Community/CPM/ANSI.HC` and `Z802.HC` (2 files) have no identified license for those HolyC wrappers. A nested README releases BDS C source/binaries into the public domain, but does not expressly license these `.HC` files; they remain `unclear_scope_no_known_license`.
- TempleOS `Credits.DD` mentions a Std font said to be FreeDOS/public-domain, a Cyrillic font reportedly used without permission, ATA register/command material with Linux/spec history, a heap algorithm attributed to Ticketmaster, LZW material attributed to a magazine, adaptive RK/ODE material associated with Numerical Recipes, photo-derived game assets, PCI database content, and KJV/Webster material from Project Gutenberg, among other credits. These are recorded as evidence IDs in the JSON. Exact code/asset boundaries are not stated in the credits, so the matching HolyC inputs are conservatively marked as `public_domain_claim_unverified`, `permission_unclear`, `unclear_lineage`, or `unreviewed` as appropriate. Filename keyword mapping does not prove derivation. There were no `.HC`/`.HH` filenames explicitly named Heap, LZW, or PCIDevice; these credit exceptions remain unmapped rather than silently ignored.
- The corpus includes 130 `Apps/Psalmody/` files, including program files and song examples. The credits associate KJV/Webster text with Project Gutenberg, but this audit did not map lyrics or embedded textual material file by file. Those entries remain `unreviewed_possible_third_party_text_or_music`; a name, location, or credits reference alone does not establish authorship or rights.
- Remaining rows retain the Aiwnios root-license evidence with `permissive_notice_scope_uncertain`. They also have inline marker labels (presence-only; no text copied) and exact archive/pinned comparison results in the per-file ledger. These are triage classifications, not legal opinions or clearance decisions.

The official Aiwnios GitHub page currently advertises BSD-3-Clause: [aiwnios/Aiwnios](https://github.com/aiwnios/Aiwnios). This is corroborative context, not a commit identity for the local ZIP. GitHub's licensing guidance explains that repository license metadata may not account for dependency/other documented licensing and should not replace file-level scope review: [GitHub license documentation](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).

### File classification counts

Each manifest row has one primary triage class; classes describe evidence quality/scope, not permission outcomes.

| Primary class | Files |
| --- | ---: |
| Permissive notice, scope uncertain | 332 |
| Permissive custom grant, terms need review | 35 |
| Copyleft GPLv3 notice | 1 |
| Public-domain claim, unverified | 1 |
| Permission unclear | 1 |
| Unclear lineage | 5 |
| Unclear asset lineage | 1 |
| Unclear scope, no-known-license | 2 |
| Unclear lineage, no subtree license (EXODUS lead only) | 6 |
| No-known-license, unclear lineage (TOOM) | 30 |
| Unreviewed possible third-party text/music | 130 |
| Unreviewed asset/code lineage | 14 |
| **Total** | **558** |

## Weight implications

The TERRY v0.0.3 training script reads the Aiwnios ZIP, filters `.HC`/`.HH`, hashes raw source bytes, removes exact duplicates, maps non-ASCII bytes to `?`, and trains a 128-token model. Therefore the step-1000 parameters are trained on this mixed corpus; learned parameters can encode or reproduce source patterns. This is not a finding that any particular weight reproduces a particular file. No memorization/output audit or rights analysis of generated continuations was performed.

I found no evidence that the TERRY step-1000/step-1100 weights, or their FP32/FP64 conversions, are trained solely on original Larity Labs code/data: the recorded source is the mixed Aiwnios `.HC`/`.HH` corpus. The training-smoke model is the only inspected weight family here whose manifest declares TERI-generated synthetic inputs; that is a pipeline fixture classification, not a useful-model or independently adjudicated ownership claim.

- Baseline `checkpoint.pt`: 2,091,189 bytes, SHA-256 `CC6FEB44131FD265A7A0BC12217827A4876D2C5E3557160CF7CC7D9F8EFF4591`; archive is `baseline/TERRY-v003.zip`, SHA-256 `C90DF4A66380398BB4A48D177054446151BEBD7BC9060463103AD6C327AEA6C5`. The recorded model has 172,544 parameters and baseline step 1,000.
- Step-1,100 continuation `experiments/m0-reproduction/TERRY-v003/checkpoint.pt`: 2,091,317 bytes, SHA-256 `284E9BF4152D76E0EBA8F5D0A9141BB2A7667BDE9ECA540DD605ED8C60CF2908`. The run uses the same corpus/code and resumes the earlier checkpoint; its weights inherit the same unresolved corpus provenance. Exact pre-run checkpoint-copy hash was not captured.
- FP32/FP64 TERIModel v1 files are format conversions, not independent training: FP32 690,256 bytes, SHA-256 `66380B5E8EBF28134A3D18D602EB029F5E9FFFBA47872C6E8F8EE6FE8AFF4CE6`; FP64 1,380,432 bytes, SHA-256 `03C692BDFB97CAE34B8B302EF009782E61765306BF033B3E8CE1633A609EB67C`. Verification records bind them to the same checkpoint payload; they inherit the source-rights uncertainty.
- The `experiments/training-smoke/` model is different: its manifest labels the 5,352-byte train and 1,536-byte validation strings as TERI-generated synthetic test data; SHA-256 values are `A2070E89B884F919B280EBF2340E5DAF18422323128D6C87000F2E44A91C2B80` and `8B0E75C671BC5539E656822AAF2A4A2B4A6645AFDF1D26849D58FD420D05A8BC`. It began from random initialization, ran 8 then 2 steps, and has 2,772 parameters. The resulting checkpoint (SHA-256 `28730B29C862D38464E696D5EE7A107B652C3F94DE399FFE40529361528BF4CD`) and TERI format pack (SHA-256 `46CE0E7CC6B611FBCC4AD59111648FDAC4843681ED9C1EAA977BBB5E0921697C`) are mechanics fixtures, not useful trained language models. Their internal-data classification depends on TERI's own authorship and rights declaration, which this file audit did not independently adjudicate.

## Method and reproducibility

Run from the project root: `python research/source-rights-audit-2026-11-28/audit_corpus.py`. The script reads the manifest, archive, and pinned source tree; recalculates per-file raw SHA-256/size; compares same-path and basename candidates bytewise and with line-ending normalization; detects presence-only rights markers; associates evidence IDs using path/credit leads; writes `audit.json` and `audit.csv`. No content snippets are emitted. This is exact/hash comparison, not fuzzy similarity; it does not detect edited/moved copies, translations, data embedded in code, or derivation not represented by byte identity.

Inputs: manifest SHA-256 `D20277852576BACAD2892E3F4E4B9E34B1824DC125A25A87AFEBD1F64A0C60D5` (display grouping normalized in the JSON); Aiwnios ZIP SHA-256 above; pinned source folder `templeos/research/interactive-compiler-include-audit-20261128T081617-1572df/source`, associated in the prior source audit with `cia-foundation/TempleOS` commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. Per-file exact expected and observed hashes, splits, license evidence IDs, classifications, comparison results, and notice hashes are in the CSV/JSON. External pages were checked on 2026-11-28; they can change and do not establish the local archive revision.

## Gaps and interpretation

This is not a legal opinion. It does not clear the corpus or weights for redistribution, commercial use, publication, or training. It does not assume that any category is forbidden. A rights-cleared training corpus would require at least a versioned source checkout, per-file lineage and license mapping, review of every listed credits exception and embedded textual/music/asset data, and counsel's interpretation of the relevant grants. Until then, retain the historical dataset/weights as `historical_unreviewed`; conversions and continuations inherit that status. The synthetic training smoke is distinct and useful for pipeline mechanics only.

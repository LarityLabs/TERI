# DolDoc sprite-reference parser slice

Date: 2026-11-29  
Workspace: repository root

## Change

The deterministic DolDoc subset parser now accepts the `SP` command in addition to its existing formatting, text, indentation, color, and link tokens. A synthetic fixture covers formatting (`FG`, `TX`, `UL`, `ID`), an internal link (`LK`), and a TERI-authored sprite reference (`SP`). The parser preserves command bodies and argument spelling, including quoted text and `BI` values; it does not evaluate expressions, resolve a resource, load a sprite, or render graphics. The fixture is TERI-authored synthetic material, not a TempleOS document.

## TempleOS behavior evidence

Technical behavior was checked against the pinned `cia-foundation/TempleOS` v5.03 source snapshot at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`, rather than relying on a third-party rendered mirror. The source inventory records these exact blob hashes:

| Pinned source file | SHA-256 | Relevant behavior | Source-rights screen |
| --- | --- | --- | --- |
| [`Doc/DolDocOverview.DD`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/DolDocOverview.DD) | `2A6F6D99D87A464072AF5C9B563A9747AD0076DD1E6BEE0C5F4CC48121090C43` | Dollar-delimited tag grammar; `SP` is a sprite command; `BI` associates sprite identifiers. | `creator_pd_claim_provisional_file_lineage_unverified` |
| [`Adam/DolDoc/DocInit.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/DolDoc/DocInit.HC) | `632323687ACE48932393ED987431A780BF0E901F192968BE9113E6E82942A4AA` | Registers `SP` in `ST_DOC_CMDS` and declares its default `SP+T` flags. | `creator_pd_claim_provisional_file_lineage_unverified` |
| [`Doc/Tips.DD`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/Tips.DD) | `E74A1264BD4FA502478DD40B83007852169103F285848DE5094FCF6902E799F2` | Discusses duplicate sprites and `BI` references. | `lexical_rights_or_attribution_marker_review_required` |

These files remain uncleared for training or redistribution under the separate source-level rights audit. They were consulted to determine technical syntax only; no source text or implementation code was copied into TERI. The fixture now uses original synthetic TERI text rather than reproducing the documented sample. This source inspection does not establish local ISO identity, runtime compatibility, or the parser's correctness.

## Verification

Command: `python -m unittest tests.test_doldoc -v`  
Result: 8 tests passed. Coverage includes exact fixture round-trip, formatting/link/sprite token preservation, commas in quoted values, inert sprite-reference handling, and malformed/unsupported input rejection.

This verifies deterministic parsing and serialization only. It is not evidence of DolDoc semantic understanding, sprite loading, document rendering, or native TempleOS compatibility. No QEMU, original TempleOS, Aiwnios, or model/training execution was used.

## Supported boundary

Current recognized two-letter commands are `TX`, `FG`, `BG`, `FD`, `BD`, `ID`, `UL`, `IV`, `BK`, `LK`, and `SP`; bare identifier-like color tokens are retained as candidates. Commands outside that set are rejected. Argument expressions and references are opaque text. The parser does not check the color palette, command-specific arity, target existence, sprite data, or native rendering semantics. DolDoc commands outside the subset, embedded binary content, sprite insertion/loading, macros, widgets, and HolyC execution remain unsupported.

## Changed artifact hashes

SHA-256 (captured after this change):

- `tools/doldoc.py`: `6E9345B9511D83D41D067D5ACA6856078F071931CBBDEF62719A402C3823F02F`
- `tests/test_doldoc.py`: `E473CB494D24EDE62F3056644C3365ED0E150BEB00395C1A2F3A8DC3A68CFA49`
- `tests/fixtures/doldoc/minimal.dd`: `610BCF600831B7C6173CD6956CFE844F1BD28904ACA0F9DF9EE570B1550F80AB`

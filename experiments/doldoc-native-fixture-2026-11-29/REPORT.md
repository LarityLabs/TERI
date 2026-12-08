# TERI-authored native DolDoc fixture

Date: 2026-11-29  
Canonical workspace: repository root  
Runtime: host-only parser validation; original TempleOS and Aiwnios not run.

## Deliverable

Added two small TERI-authored `.DD` documents for future native viewing and link-navigation work:

- `TERI_DolDoc_FieldNote.DD` (373 bytes): title, foreground color, text, indentation, underline, and a local document link.
- `TERI_DolDoc_Guide.DD` (271 bytes): the companion link target.

The fixture text and link label are original. The tag choices and the local file-link argument form were checked against the pinned TempleOS v5.03 `Doc/DolDocOverview.DD` at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. In particular, the upstream examples place the visible label first and the `A=` target second. The upstream file remains under the separate provisional rights review; it was read as a technical reference and no upstream text or code was copied into these fixtures. Source: [pinned TempleOS DolDoc overview](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/DolDocOverview.DD).

The documents use commands supported by TERI's deterministic subset parser. The parser stores link arguments as inert strings; the host verifier checks that the exact target string and companion document are present, but does not follow the link.

## Verification

Command, run from the repository root in PowerShell 7.6.9:

```powershell
& .\.venv\Scripts\python.exe .\experiments\doldoc-native-fixture-2026-11-29\validate_fixture.py
```

Python 3.11.9. Result: `host_parse_round_trip: PASS` for both documents; expected command order and the local link arguments matched; serialization output was byte-identical to each UTF-8 input. Machine-readable evidence is `evidence/validation.json`.

SHA-256:

| Artifact | SHA-256 |
| --- | --- |
| `TERI_DolDoc_FieldNote.DD` | `FF1E6D7505E4ECA98E8C9DEE7828A684CE0ABE4217DBCA21EE54DC3A423A1114` |
| `TERI_DolDoc_Guide.DD` | `70011EDFE4618E2EA6DE80E265B55828AD16735AA011F73AAF40B95130E501AF` |
| `validate_fixture.py` | `A6A4E42E7244465C93B1808FF0BA9072432F85E08A6604D784FFC91126715370` |
| `README.md` | `B8707C2A00C48C6E58266391ACF7C3DCCDEF66466473FEF835F11A8F226D7B48` |
| `evidence/validation.json` | `4AA246BCAA1C008635AD26F53BCB17CA857707D9B444E5ABA86FA76B9FC35424` |
| parser used, `tools/doldoc.py` | `6E9345B9511D83D41D067D5ACA6856078F071931CBBDEF62719A402C3823F02F` |

## Limits and next native gate

No Aiwnios run was done: the available setup does not establish that it executes TempleOS DolDoc parser or renderer behavior. No original TempleOS run was done in this subtask. Therefore these results establish only host parsing and lossless round-trip under TERI's limited parser. They do not establish TempleOS parsing, display layout, colors, underline rendering, filesystem path resolution, or link navigation. The native guest check remains pending.

The two fixture documents and this report are original documentation governed by the repository's CC BY 4.0 documentation policy. The validator is original TERI software under Apache-2.0. No claim is made over third-party TempleOS source materials.

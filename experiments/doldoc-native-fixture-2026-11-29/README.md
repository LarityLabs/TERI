# TERI native DolDoc field note

This experiment adds two small, original TERI-authored `.DD` documents. The field note exercises a title, foreground color, text formatting, indentation, underline, and a local document link. The companion guide makes that link target concrete. No TempleOS source text or code is included.

The fixture uses the TempleOS v5.03 DolDoc syntax documented in the pinned upstream `Doc/DolDocOverview.DD` snapshot (commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`). That file was consulted as a technical reference only; its terms and source-level rights review remain separate. The `LK` argument order and local file link form follow the documented syntax. See the pinned [upstream overview](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Doc/DolDocOverview.DD).

## Host validation

From the repository root, run:

```powershell
& .\.venv\Scripts\python.exe .\experiments\doldoc-native-fixture-2026-11-29\validate_fixture.py
```

The validator imports TERI's limited deterministic parser, checks the expected command sequence, rejects executable macro tags in the fixtures, and requires exact source-to-serialization equality. It writes `evidence/validation.json` with the fixture and parser SHA-256 hashes.

## Native viewing

Copy both `.DD` files into a writable TempleOS directory as `TERI_DolDoc_FieldNote.DD` and `TERI_DolDoc_Guide.DD`; open the field note in TempleOS's native document editor/viewer and exercise the local link. This guest-side check has not yet been run. No Aiwnios run was performed because the available evidence does not establish that Aiwnios exercises TempleOS DolDoc rendering semantics.

The fixture and this research note are TERI original documentation governed by the repository's CC BY 4.0 documentation policy. The host parser and validator remain TERI software under Apache-2.0. This note makes no rights claim over TempleOS source material.

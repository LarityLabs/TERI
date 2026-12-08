# Clean-room v2 generation probe

**Date:** 2026-11-29  
**Status:** Aiwnios invocation succeeded; 8 bounded generations captured  
**Runtime:** Aiwnios on Windows x64, not original TempleOS

## Scope

This bounded Priority C probe used only the public clean-room v2 model export. It used eight self-authored prompts (two each for language, arithmetic, HolyC, and DolDoc), fixed per-prompt seeds, and the existing `TempleLM.HC` reply function. It did not train or tune the model, read an official evaluation split, or use TERRY weights or data.

## Result

All 8 generations returned successfully and exactly 20 bytes each, within the requested 20-token bound. The outputs were captured byte-for-byte as uppercase hex in `report.json`; their readable forms, diagnostic counts, and explicit expected-property checks are in the same file. The full Aiwnios stdout/stderr stream, including startup diagnostics and every output byte in decimal, is `aiwnios-run.log`.

| Category | Cases | Expected properties met |
| --- | ---: | ---: |
| Language | 0/2 | 0/2 |
| Arithmetic | 0/2 | 0/2 |
| HolyC | 0/2 | 0/7 checks |
| DolDoc | 0/2 | 0/3 checks |
| **Total** | **0/8 prompts** | **0/14 checks** |

Each reply was 20 bytes; mean non-whitespace byte fraction was 0.81875; mean unique-byte fraction was 0.7625; repeated bigrams beyond their first occurrence totaled 5 across the 8 outputs. All outputs missed at least one explicit expected property. These checks are narrow prompt-specific diagnostics, not a general quality score.

Aiwnios also printed pre-existing missing `T:/Headers.HH` and `God` startup diagnostics and function-signature warnings, but returned exit code 0 and emitted `PROBE_PASS`. They did not prevent this run.

## Reproduction

From `.-cleanroom-v2.teri`, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`. Prompts and expected properties are in `prompts.json`. `report.json` records every seed, per-case output bytes, checks, commands, tool versions, and SHA-256 hashes for the prompt file, runner, harness, model, runtime source copies, Aiwnios executable, runtime fixtures, and full output log.

## Limits

The probe establishes that the clean-room v2 export can produce bounded output through the shared HolyC chat function in Aiwnios. The results show no success on these eight prompt-specific expected-property checks. The small, self-authored sample is not an official evaluation, broad capability result, or original TempleOS compatibility evidence.

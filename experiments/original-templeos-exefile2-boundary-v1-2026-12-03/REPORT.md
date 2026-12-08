# Original TempleOS ExeFile2 loader boundary

**Campaign:** `TERI-ORIGINAL-TEMPLEOS-EXEFILE2-BOUNDARY-V1-20261203`  
**Status:** Exact source read and digest passed; `ExeFile2` reported `Undefined identifier at "::"` before its return marker. `LastFun` was not called. No model was staged.

## Question

Does the existing clean-room v2 source-only loader bundle return from TempleOS `ExeFile2` before the separate `LastFun` dispatch, avoiding the earlier `RunFile`/`LastFun` ambiguity?

## Input and runtime

This run reused the 10,074-byte derived source from the preceding compile-only probe. It retains the SHA-256, model-loader, and tokenizer definitions, with the final `ProbeLoad` body replaced by a marker. Its SHA-256 is `91C954E0A5BCCF85C65ED9E1F4609D42506EDC921CEB5E20F5D5D17F0E14A814`; the original 10,691-byte bundle is `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E`. Host raw FAT32 readback matched the derived source exactly. No `MODEL.TER` was staged.

The guest was original TempleOS v5.03 under QEMU 11.1.3 TCG with networking disabled and a fresh disposable QCOW2 overlay. The original ISO and helper FAT32 base disk were mounted read-only and retained their recorded SHA-256 hashes.

## Guest result

In the same guest session, `FileRead` reported 10,074 bytes with first byte `/`. The guest FNV-1a64 value `9683ADD7131D12B8` matched the host value. The exact submitted command was:

```text
ExeFile2("C:/TLMTEST.HC");Print("PROBE_EXEFILE2_RETURNED");
```

The screenshot shows TempleOS reporting `Undefined identifier at "::"` and an exception stack including `LexExcept`, `ExeFile2`, and parser frames. `PROBE_EXEFILE2_RETURNED` did not appear. Per the stop rule, a separate `LastFun;` command was not issued. A source search found no literal `::` in either the original bundle or the derived source.

A read-only Luna review of the pinned TempleOS v5.03 source narrowed the diagnostic: `LexPutToken` prints the current lexer token, and the parser's `Undefined identifier at` path treats an unresolved identifier as a possible goto label, then errors if the following token is not one colon. The screenshot associates the error with `C:/TLMTEST.HC,0288`; source line 288 is the closing brace of the tokenizer-config check, not a literal `::`. This makes the displayed token/location insufficient to identify the triggering construct; token position or parser state may be displaced, but that remains unproven. Because `ExeFile2` itself throws before returning, the failure is before `LastFun` dispatch; the earlier `RunFile`/`LastFun` hypothesis is not supported for this observed failure. The review is recorded against the pinned source audit at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` in [the local audit](../../templeos/research/interactive-compiler-include-audit-20261128T081617-1572df/report.md).

The guest proves exact file readability and the observed `ExeFile2` diagnostic, but not successful compilation, return, function dispatch, model loading, or inference. The prior source-only `RunFile` attempt's `Invalid Opcode` remains a distinct observation.

## Integrity and scope

- `exefile2-result-5s.png` SHA-256: `313838A42FA61994DA57BA7EDD498DCEB9DB392003BECBEC425D5C72343B189C`.
- `exefile2-command.txt` SHA-256: `98AD55E3C6EB97AB566A14263BAFFCE75A0A91DA56383ADB29C01F47399A5068`.
- The original TempleOS ISO and FAT32 base image were unchanged; the fresh overlay passed `qemu-img check`; QEMU shut down cleanly.
- No model, corpus, training, final-evaluation data, or paid compute was used.

Machine-readable observations and all retained run evidence are in [the run directory](../native-templeos-dev/runs/original-model-loader-exefile2-lastfun-cold-v1-20261203/guest-observation.json). The command and screenshot are linked from that observation.

## Next bounded diagnostic

First run the same `ExeFile2(...);Print("...RETURNED");` control on the previously verified one-line `Print("MINIMAL_FILE_EXEC_OK");` fixture in a fresh overlay. Verify its guest read and digest, then capture whether `ExeFile2` returns. Do not call `LastFun`; this control only separates the general compiler/include path from the large-bundle parse failure. If it passes, bisect balanced source prefixes around the tokenizer-config block with guest read/hash before each `ExeFile2` attempt. Do not stage weights until the source compile boundary is understood.

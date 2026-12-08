# Native TempleOS development workflow

This workflow provides a repeatable host-side wrapper for isolated original TempleOS experiments. It keeps the original v5.03 ISO and the FAT32 helper disk as recorded inputs, and attaches only a fresh QCOW2 overlay as the writable guest disk.

**Runner validation (2026-11-29; follow-up 2026-12-03):** The runner uses a non-consuming TCP-listener check, separate loopback HMP/QMP endpoints, networking-disabled guests, and graceful HMP/QMP shutdown. Original TempleOS v5.03 boot, QMP screenshots, prompt input, and shell evaluation have been observed. The 2026-11-29 notes below preserve failures as originally observed: at that time, two 10,108-byte `RunFile` cases showed a driver/FileRead stack before markers. Five fresh-overlay follow-up probes on 2026-12-03 succeeded, including a cold first-call `RunFile` of the exact historical source and a same-session `FileRead` plus full digest before `RunFile`. The small-source failure is not currently reproducible; its cause is unknown. A separate 10,074-byte source-only model-loader bundle passed guest `FileRead` and digest verification but faulted with `Invalid Opcode` at RIP `0x3` before its entry marker. That historical boundary failure was followed by a full-bundle model load and forward pass, then a five-token greedy generation run matching an independent host sequence. See [the small-source follow-up](../experiments/native-templeos-runfile-probe-v1-2026-12-03/REPORT.md), [the loader boundary report](../experiments/original-templeos-model-loader-compile-v1-2026-12-03/REPORT.md), [the forward-pass report](../experiments/original-templeos-model-forward-v1-2026-12-03/REPORT.md), and [the generation report](../experiments/original-templeos-model-generation-v1-2026-12-03/REPORT.md).

The launcher is [Invoke-TeriTempleOSDevRun.ps1](../tools/templeos/Invoke-TeriTempleOSDevRun.ps1). Run it from the canonical repository root with PowerShell 5.1 or newer. It rejects paths outside the workspace, refuses to reuse an existing run directory, records input SHA-256 hashes, checks the new overlay, binds both QEMU monitors to loopback, disables guest networking, and records exact arguments and tool versions. The ISO is mounted read-only. It never edits or deletes the base disk, ISO, checkpoint, or prior evidence. On stop, it checks the recorded QEMU executable and exact overlay before signaling; it tries HMP first and QMP second, and never force-terminates QEMU.

## Direct FileRead size sweep — 2026-12-03

A controlled sweep on original TempleOS v5.03 verified guest `FileRead` for deterministic 1,024, 4,096, 8,192, 10,000, 10,108, and 10,112-byte inputs staged on a FAT32 helper disk. At each size the guest-reported length and FNV-1a 64-bit digest matched the source manifest. The 10,112-byte read and scan were run in separate commands after a combined expression raised an exception; the cause remains unresolved. This proves only that the tested direct read works through 10,112 bytes. It does not set a maximum or explain the earlier `RunFile` failures. The experiment did not run a model. See `experiments/native-templeos-file-read-sweep-v1-2026-12-03/REPORT.md`.

## Historical 10,108-byte RunFile follow-up — 2026-12-03

Five fresh-overlay probes succeeded in original TempleOS v5.03. Most directly, the exact historical 10,108-byte source was read in the guest, its full FNV-1a64 digest (`884A9FF84DFF902A`) matched the host, and a subsequent first `RunFile("C:/TLMTEST.HC");` call displayed the parse and entry markers before returning to the prompt. Separate cold-call, `ExeFile2`-preceded, model-present, and source-structure controls also succeeded. The historical model-present control only staged an inert file; its source did not load it.

The 2026-11-29 `RunFile` failure has not reproduced, but its cause remains unknown. The direct-read size sweep and the unexplained combined 10,112-byte expression exception remain separate findings. These helper runs do not verify TERI model loading, inference, or a general file-size limit. See [the complete probe report](../experiments/native-templeos-runfile-probe-v1-2026-12-03/REPORT.md) and the [same-session observation](../experiments/native-templeos-dev/runs/original-fileread-then-runfile-cold-10108-v1-20261203/guest-observation.json).

## Clean-room loader source-only boundary — 2026-12-03

A 10,074-byte derived copy containing the clean-room loader, SHA-256, and tokenizer definitions was read and fully FNV-hashed by original TempleOS v5.03. The entrypoint was changed only to print a marker and did not invoke the model loader; no model file was staged. The first cold `RunFile` call faulted with `Invalid Opcode` at RIP `0x3` before that marker. The exact source bytes were therefore guest-readable, while parsing/compilation/dispatch/entry remained unresolved. At that time, the next bounded diagnostic was to separate `ExeFile2` return from `LastFun` dispatch; a later full-bundle probe completed a native forward pass. `LastFun` dispatch itself remains unqualified. See [the report](../experiments/original-templeos-model-loader-compile-v1-2026-12-03/REPORT.md).

## Clean-room model load and forward pass — 2026-12-03

A fresh disposable overlay staged the 21,540-byte loader/forward probe and the 690,256-byte clean-room v2 model. Original TempleOS v5.03 returned from `ExeFile2`, loaded the file, passed the model's embedded payload SHA-256 check, decoded 172,544 FP32 weights, and encoded explicit `Hello` bytes as `[72, 101, 108, 108, 111]`. The canonical `TLMForwardLast` then produced 128 finite logits. Against a CPU PyTorch 2.7.1+cpu float64 reference from the same checkpoint, both argmax values were 119 and the maximum absolute logit difference printed as `1.7e-14`. This verifies one real model forward pass in original TempleOS; it does not verify multi-step generation, user-facing application behavior, native training, or checkpoint persistence. Full source lineage, hashes, markers, and captures: [the experiment report](../experiments/original-templeos-model-forward-v1-2026-12-03/REPORT.md) and [the finalized guest run](../experiments/native-templeos-dev/runs/original-templeos-model-forward-v3-20261203/).

## ExeFile2 compile boundary follow-up — 2026-12-03

The same exact bundle and fresh-overlay guest read/hash were then used with `ExeFile2("C:/TLMTEST.HC");Print("PROBE_EXEFILE2_RETURNED");`. TempleOS reported `Undefined identifier at "::"` before the return marker; the source has no literal `::`, and `LastFun` was not called. Luna's read-only review of pinned TempleOS compiler/parser source traced the message to tentative goto-label parsing. The screenshot reports `C:/TLMTEST.HC,0288`, where line 288 closes the tokenizer-config check. The precise trigger remains unknown. This moves the observed boundary to parser/compiler handling before the `ExeFile2` return; it does not implicate last-function dispatch. See [the ExeFile2 report](../experiments/original-templeos-exefile2-boundary-v1-2026-12-03/REPORT.md).

## One run

Use a new run name for each experiment; the script preserves every run directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Preflight -RunName inference-probe-01
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Prepare -RunName inference-probe-01
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Start -RunName inference-probe-01
```

The intended launch uses SDL, while stdout/stderr, version, and full command records are written under `experiments\native-templeos-dev\runs\inference-probe-01\`. `Screenshot` uses authenticated loopback QMP and writes PNG. `SendKeys` uses the persistent loopback HMP proxy; confirm each guest response in a screenshot before interpreting it. A short bounded input sequence can be sent when needed:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action SendKeys -RunName inference-probe-01 -KeySequence '1,shift-equal,1,semicolon,ret'
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Screenshot -RunName inference-probe-01 -ScreenshotName arithmetic.png
```

HMP key injection only records that QEMU received key events. It does not prove that TempleOS received the intended characters or executed the command. Inspect the screenshot and guest output before recording a result.

Shut down and verify the run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Stop -RunName inference-probe-01
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Finalize -RunName inference-probe-01
```

`Stop` verifies the recorded executable and overlay, tries HMP `quit`, then uses the distinct loopback QMP endpoint if HMP fails or QEMU does not exit. Both shutdown paths have passed on original TempleOS wrapper runs. QMP screenshot capture is verified; the HMP screenshot operation remains unreliable and is not used by the wrapper. `Finalize` rechecks protected input hashes and the isolated overlay. HMP key delivery is verified for prompt responses, simple shell evaluation, and the recorded helper probes. Direct `FileRead` and `RunFile` of the tested helper source are confirmed under the conditions in the reports. One original TempleOS clean-room model load, tokenizer execution, forward pass, five-token greedy generation, token-0/token-127 cases, exact-context rolling generation, over-context rejection, one five-byte tokenizer decode round-trip, and one five-token generation-to-decoded-bytes fixture are verified. Broader prompt/token and decoder boundary coverage, application behavior, native training, and checkpoint persistence remain unverified; see the [decoder report](../experiments/original-templeos-tokenizer-decode-v4-2026-12-03/REPORT.md) and [generation-to-bytes report](../experiments/original-templeos-generation-decode-v1-2026-12-03/REPORT.md).

At any point, inspect the recorded process and run state with:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\templeos\Invoke-TeriTempleOSDevRun.ps1 -Action Status -RunName inference-probe-01
```

## Scope and next step

The harness makes host launch, overlay creation, QMP screenshots, shutdown, and integrity evidence repeatable. It does not yet auto-run a guest startup script or establish serial output. No kernel changes are made. Direct `FileRead` passed through 10,112 bytes for the tested pattern; this is not a maximum-size result. Earlier read failures from commands injected with the HMP key name `period` were malformed inputs because that key did not enter a dot; use `dot` for a period. The old 10,074-byte source-only compiler/runtime fault and the 10,112-byte combined-expression exception remain historical unresolved findings. The current native gates are broader prompt/token parity beyond the validated fixtures, the unresolved Drv::BlkRead source-load failure before tokenizer decode entry, end-user application behavior, native training, and checkpoint persistence. Keep any configured disk separate from the read-only original ISO and do not treat it as an original installation image.

Guest automation and startup behavior remain unverified until exercised in original TempleOS. A QEMU boot, host-side parser check, or screenshot alone does not pass a TERI model-loading, neural-forward-pass, or generation gate.

### Startup-hook source audit (2026-11-29)

A host-only review of pinned TempleOS v5.03 source found a user-space boot path that is technically suitable for a disposable development disk: `KMain` executes `StartOS`; `StartOS` includes `MakeHome`; `MakeHome` includes `HomeSys`; the first terminal started by `HomeSys` includes `/Home/Once.HC`. The original `Once.HC` describes this first-terminal startup hook and supports a customized `/Home` override. This is source-supported plausibility only. No verified installed development disk is present, and no guest startup hook or result-file round trip has been tested. The two prior 128 MiB disk experiments are explicitly incomplete and are not bootable-disk candidates without positive inspection.

The next safe gate is to identify an already-permitted, successfully installed TempleOS disk or create a new, separately named disposable install candidate. Inspect it read-only and record its provenance, size, hash, boot structures, and `/Home` contents before preparing a fresh overlay. Only then test a minimal `/Home/Once.HC` that writes a unique result file and verify that file after clean shutdown. Do not reuse an incomplete disk based on its filename or the prior install prompts. The source audit and pinned file hashes are in [the native startup source audit](../experiments/native-templeos-dev/source-audit-20261129/REPORT.md).


## Tokenizer decoder source-load diagnostic — setup correction, 2026-12-03

The earlier v1-v3 decoder attempts omitted the `Mount;` setup needed to map the FAT32 helper disk to `C:`. Their `Drv::BlkRead` errors therefore occurred before decoder entry and do not establish a decoder defect or source-size limit. After mounting, direct guest `FileRead` read all 22,229 bytes of the verified base source and matched the host FNV64. A later original TempleOS v5.03 run loaded the canonical decoder and passed one exact five-byte ASCII round-trip; a separate run passed a five-token model-generation-to-byte-decoding fixture. Preserve the v3 report as the accurate record of that individual failed run; the later evidence and correction are documented in the [decoder follow-up](../experiments/original-templeos-tokenizer-decode-v4-2026-12-03/REPORT.md) and [generation-to-bytes report](../experiments/original-templeos-generation-decode-v1-2026-12-03/REPORT.md).

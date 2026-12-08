# Independent review — correct-case original TempleOS load attempt

**Date:** 2026-11-29  
**Scope:** Offline review of the latest one-boot capture, exact staged bundle, and pinned TempleOS v5.03 source. No QEMU was started and no run/source evidence was edited.

## Observed result

The staged bundle is `run/TLMTEST.HC` (10,724 bytes, SHA-256 `CEFA460E2B2BBF3A5074E136BFE79717B58C472911C6FFF536F6EBC5160FB297`). It ends with the top-level `Print("PROBE_FILE_PARSE_DONE");` statement at line 318; its `ProbeLoad()` function contains the first model-load marker at line 302, then calls `TLMModelLoadV1` at line 304. The staged model is `run/inputs/MODEL.TER` (690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`). The pre-stage inventory matches both source and model hashes. `stage-output.json` and the host overlay verification record document the FAT staging/readback checks.

`typed-before-submit.png` visibly shows `RunFile("C:/TLMTEST.HC");` with the filename uppercase. The same prompt, individually shifted HMP keystrokes, submission command and screenshots are retained in `run/evidence/`. The 3-second post-submit screenshot already shows `Fault:0x06 Invalid Opcode`, `Err Code:00000000`, and `RIP:0000000000000003`. Captures at 15 and 30 seconds show the same debugger state. The captured guest-error log is empty. No `PROBE_FILE_PARSE_DONE`, `PROBE_STAGE_START`, `PROBE_STAGE_MODEL_LOAD_BEGIN`, `MODEL_STAGE_FILE_READ_BEGIN`, or later marker is visible in those captures.

This improves on the earlier mixed-case attempt: the visible command now matches the staged uppercase FAT alias. It still does not directly prove a guest-side read of `TLMTEST.HC`; the file and path are not echoed by the guest as a successful read result. The existing 32-byte fixture proves `ExeFile2` can include and execute a tiny file at the uppercase path, but it does not exercise `RunFile` or this bundle.

## Execution-path analysis

Pinned `Compiler/CMain.HC` defines `RunFile` as `ExeFile(name, ...)` followed by an unconditional `LastFun(argc,argv)` call. `ExeFile` constructs an include statement and passes it to `ExePutS`. `ExePutS` catches compiler/break exceptions and returns; the `RunFile` code still proceeds to `LastFun`. The same file implements `RunFile2` via `ExeFile2` plus `LastFun`, while `ExeFile2` throws exceptions instead of catching them. Pinned `Kernel/KTask.HC` shows `ExeCmdLine` compiling each statement and calling generated machine code unless just-load mode is active. Pinned `Compiler/CMisc.HC` shows `_LAST_FUN` loading `Fs->last_fun` and calling its `exe_addr` when non-null; `Compiler/PrsLib.HC` updates `Fs->last_fun` while compiling a function.

These facts make the `RunFile`/`LastFun` boundary a strong diagnostic target. They do **not** identify why execution reached RIP 3. In particular, the debugger does not expose a return address, source line, instruction bytes, or last-function pointer, so it cannot show that `LastFun` called address 3. A failure during source compilation/execution, a caught include/compiler failure followed by stale or invalid last-function dispatch, an issue in the generated function entry, and another guest runtime error remain possible. A missing file is less likely than in the prior attempt given the corrected visible path and successful host staging, but guest-side file reading is not yet directly evidenced.

## Confidence and limits

- **High confidence:** original TempleOS entered its debugger after the correctly cased `RunFile` command; the observed exception is `#UD`/invalid opcode at RIP 3.
- **High confidence:** the screenshots do not establish successful bundle parsing, guest source readback, model loading, tokenization, or neural computation.
- **Moderate confidence:** the `RunFile` to `LastFun` handoff is a useful single boundary to isolate, because it is unconditional after `ExeFile` in pinned source.
- **Low confidence:** the fault was specifically caused by invalid `LastFun` state. The current capture has no direct pointer or control-flow evidence for that diagnosis.
- **Not supported:** claims that TempleOS cannot compile the TERI source, that CPU instructions are unsupported, or that neural computation failed. No opcode bytes/disassembly or model-stage marker was captured.

## One-variable next diagnostic

On a fresh disposable overlay, keep the original ISO, QEMU settings, uppercase input discipline, host staging procedure, and guest command `RunFile("C:/TLMTEST.HC");` unchanged. Replace only the large bundle with a tiny staged source containing one simple named `U0` function that prints a unique marker, with no model loader, globals, arrays, or helper routines. Capture the screen before submit and immediately after. This tests the same `RunFile` + implicit `LastFun` path used by the failing run while removing the TERI bundle as a variable.

- If the tiny `RunFile` fixture also faults at RIP 3, focus next on `RunFile`/`LastFun` dispatch.
- If it prints and returns, the generic file path and implicit dispatch work for the small case; then bisect the existing bundle by adding sections in order, keeping `RunFile` fixed and preserving a marker after each added section.

Do not interpret either result as model inference. First require a visible file-read/parse boundary, then continue separately through header, payload, tokenizer, forward-pass, logits, and generation gates.

## Pinned source references

- `Compiler/CMain.HC` (`RunFile`, `ExeFile`, `ExePutS`, `RunFile2`): https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/CMain.HC
- `Kernel/KTask.HC` (`ExeCmdLine`): https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KTask.HC
- `Compiler/CMisc.HC` (`_LAST_FUN` / `LastFun`): https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/CMisc.HC
- `Compiler/PrsLib.HC` (`Fs->last_fun` update): https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/PrsLib.HC

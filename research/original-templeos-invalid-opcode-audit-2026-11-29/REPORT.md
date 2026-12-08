# Original TempleOS v2 `RunFile` invalid-opcode audit

**Date:** 2026-11-29  
**Scope:** Offline review of the preserved one-boot evidence and pinned TempleOS v5.03 source. No VM, helper process, model, source bundle, or existing evidence was changed.

## Finding

The guest capture proves that the visibly staged uppercase command `RunFile("C:/TLMTEST.HC");` was submitted and that TempleOS then displayed a generic debugger fault labeled `Invalid Opcode`. It does **not** prove that the guest read `TLMTEST.HC`, finished compiling it, entered `ProbeLoad`, or reached its first emitted marker. QEMU's guest-error log is empty; the screen shows no source line or caller trace. The failure cannot be localized to compile-time versus the first instruction of a loaded function from these artifacts.

The exact staged `TLMTEST.HC` contains a definition `U0 ProbeLoad()` at line 297 and no direct/top-level `ProbeLoad();` invocation. This is **not** by itself an omitted-call defect: pinned TempleOS `RunFile` calls `ExeFile` and then `LastFun(argc,argv)`. The `_LAST_FUN` stub reads `CTask.last_fun` and calls the stored function's `exe_addr`; the compiler assigns `Fs->last_fun=cc->htc.fun` for JIT-compiled functions. Since `ProbeLoad` is the bundle's final function definition, a successful compile should make it the `RunFile` last-function target. But because compilation progress is not recorded in the screenshot, the capture does not show whether that assignment happened before the fault.

## Evidence and exact hashes

| Item | SHA-256 | What it supports |
|---|---|---|
| Exact staged `TLMTEST.HC` (10,691 bytes) | `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E` | Static source and no explicit `ProbeLoad()` call / no `::` literal |
| Clean-room v2 `MODEL.TER` (690,256 bytes) | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` | Host staged payload identity only; no evidence the guest read it |
| Before-submit capture | `497DF2CCA3CD2F36200785EB5F6D0AF5A9C981A3BF178EC289216A57A4A6D1AB` | Shows the exact uppercase command staged at the TempleOS prompt |
| After-submit capture | `2F11C7C6E40A85C4FCAAB8549295850A5D991F3D99633FB2846BB2D4CAAC4169` | Shows debugger `Invalid Opcode` and register display, no probe marker |
| QEMU guest-error log (0 bytes) | `E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855` | No guest-error trace text was logged |
| QEMU argument vector | `8AC1FB8699B5DFE728C9FE1C3D2D4CE8697ECC52263D450E083D59BEE009712F` | Run used `-cpu qemu64`, TCG, one vCPU, 768 MiB, and `-net none` |

The v2 export and staged bundle readbacks passed host-side FAT verification. Those checks establish bytes on the overlay, not guest `FileRead`. The exact run account and integrity checks are in [the original run report](../../experiments/original-templeos-cleanroom-v2-load-2026-11-29/REPORT.md); captures are in its `load-only/evidence/` directory.

## Pinned TempleOS source trace

Source snapshot: `cia-foundation/TempleOS` commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`, the commit recorded by the local original-TempleOS provenance report. Raw source URLs below are pinned to that commit.

| Source | SHA-256 | Relevant behavior |
|---|---|---|
| [`Compiler/CMain.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/CMain.HC) | `318717F411327CDB5B4B4F2D4836E0E9EC69995F80403F0EB2B6D527B2A43647` | `ExeFile` wraps the requested file in an `#include`; `ExePutS` calls `Lex` then `ExeCmdLine`, catches `Compiler`/`Break` and returns; `RunFile` calls `LastFun` after `ExeFile` (lines 588–629). |
| [`Compiler/CMisc.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/CMisc.HC) | `78EBBE40817339BB61E79D2D9B5DBEFAB402D11397B3A7AD440219F70B1024EF` | `_LAST_FUN` loads `CTask.last_fun`, obtains `CHashFun.exe_addr`, and calls it when nonzero (lines 11–48). |
| [`Compiler/PrsLib.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/PrsLib.HC) | `4C29376DEA256CC6CA6CC5E2CB042816FB5EF6DC2AAFE54F303143A013A555E1` | JIT function compilation assigns `Fs->last_fun=cc->htc.fun` (line 303). |
| [`Compiler/CompilerB.HH`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Compiler/CompilerB.HH) | `829136AB966141DBDB6539BF1A8FB6C6291CCE55605ACF287FE6DE904FC76B48` | Declares `LastFun` as `_LAST_FUN`; does not establish how far this guest run progressed (line 10). |
| [`Kernel/KTask.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KTask.HC) | `4EA967E45C3B82A81925A4AEBD11E9DA8E6D1F4C5708DDEE6124F3E502D4188` | `ExeCmdLine` loops through statements, calls `LexStmt2Bin`, then executes the resulting code with `Call(machine_code)` before advancing (lines 302–365). |
| [`Kernel/KDbg.HC`](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KDbg.HC) | `F20FE795894DC822C9D017E6EB1E27D8DF1FA16F97AE7CA51FE225015E7ADC34` | Generic fault handler displays the fault name/error code and saved `Fs->rip`/`Fs->rsp` (lines 596–628); it does not print compiler source location or prove the fault came from the user function. |

This source trace makes “`ProbeLoad` was never called because the bundle lacks a top-level call” an unsupported diagnosis. It also does not prove that the implicit `LastFun` call successfully began. `ExePutS` catching a compiler exception followed by `RunFile` calling `LastFun` leaves more than one route to a generic fault if compilation stopped before updating `last_fun`; the actual path is not recoverable from the current screenshot.

## CPU/runtime assessment

The captured `#UD` label means TempleOS handled an invalid-opcode fault; it is not an instruction-by-instruction trace. The QEMU command specifies the `qemu64` CPU model and TCG, but neither the screenshot nor empty guest-error log gives the faulting opcode bytes or a disassembly at RIP. No evidence ties this to an unsupported CPU feature. A bad/invalid JIT entry, code-generation compatibility problem, interrupted compile path, or another guest instruction remains possible; none is established. Do not infer SSE/AVX or hardware incompatibility from this capture.

## Smallest next discriminating diagnostic

Use one fresh disposable overlay and keep the ISO, QEMU arguments, staged v2 model, current bundle contents, and uppercase `RunFile` command constant. Make only one source change in a fresh bundle copy: append this single top-level statement after the closing brace of `ProbeLoad`:

```holyc
Print("PROBE_FILE_PARSE_DONE");
```

Keep `ProbeLoad` as the final defined function; this marker is a statement, not a new function. The pinned `ExeCmdLine` loop compiles and executes each statement before advancing. `RunFile` calls `ExeFile` to finish processing the include and then calls `LastFun`. Therefore the visible marker is a boundary between processing all preceding source statements (including the `ProbeLoad` definition) and `LastFun` dispatch.

- If `PROBE_FILE_PARSE_DONE` appears and the debugger fault follows before `PROBE_STAGE_START`, the source reached and passed the appended statement; the remaining fault is in the `LastFun` dispatch or before the first `ProbeLoad` marker. This does not yet prove model-file reading.
- If `PROBE_FILE_PARSE_DONE` appears followed by `PROBE_STAGE_START`, entry into `ProbeLoad` is proven; later stage markers then locate the next completed loader step.
- If the marker does not appear and the same debugger fault occurs, the fault was before that end-of-file boundary, during compilation or execution of an earlier statement. The next evidence should expose the compiler diagnostic/source position; do not label it a loader fault.

This is a proposed discriminator only; no source or bundle was edited and no guest run was made for this audit. It tests no model capability and must not be reported as original TempleOS inference.

## Post-run path-casing correction — 2026-11-29

The subsequent boundary probe is now known to have used the wrong guest path casing. Its retained HMP key sequence shifted only the first `T` in `TLMTEST.HC`, leaving the remaining filename letters lowercase. A minimal original-TempleOS check confirmed that `C:/Tlmtest.HC` returns `File not found`, while `C:/TLMTEST.HC` successfully executes a matching staged fixture. The boundary screenshot's small font had been mistaken for proof that every letter was uppercase. See `experiments/original-templeos-exefile2-minimal-fixture-2026-11-29/REPORT.md`.

The invalid-opcode capture therefore does not establish that the bundle was read or compiled. The path mismatch is the likely immediate cause; a subsequent `LastFun` fault is plausible from the pinned `RunFile` source but remains unverified. The earlier source-processing localization is withdrawn. The next model-load run must shift each uppercase filename letter independently and retain a legible pre-submit capture.



# Original TempleOS compatibility follow-up — 2026-11-28

## Outcome

This bounded run verified basic shell evaluation only. On original TempleOS v5.03 under QEMU 11.1.3, the guest evaluated `1+1;` and displayed `ans=0x00000002=2`. A short `Print("x");` command also returned to the prompt and visibly printed `x`.

The parser incompatibility from the earlier model bundle remains **unisolated**. An attempted `::;` keystroke sequence did not appear in the guest as intended; the screenshot instead shows a lone `;` and `Missing expression at "T:108"`. This is a command-entry failure, not evidence that TempleOS rejects `::` in the original bundle. The earlier captured `Undefined identifier at "::"` remains unexplained.

The file-read/include gate was **not run**. The run stopped after the short keyboard-entry recovery test, as directed. No model, checkpoint, TERI source, or generated inference bundle was loaded or executed. No token IDs or logits were generated. Aiwnios was not involved.

## Runtime and commands

- Guest: original TempleOS v5.03, booted from the preserved ISO read-only.
- Emulator: QEMU 11.1.3; TCG; `pc`; 768 MiB; one vCPU; `qemu64`; network disabled; SDL display.
- Each helper-disk attachment used its own fresh QCOW2 overlay over the existing FAT32 test disk. The parser overlay was used; the separate read overlay was left unused. The guest mounted the FAT32 disk as `C:` and showed it in the drive table, then returned to `T:/Home`.
- Sanitized QEMU invocation (file names stand for local disposable artifacts):

```text
qemu-system-x86_64 -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -drive file=<fresh-overlay.qcow2>,format=qcow2,if=ide,index=0,media=disk -drive file=<TempleOS_v5-03.ISO>,format=raw,if=ide,index=2,media=cdrom,readonly=on -net none -display sdl -monitor tcp:127.0.0.1:4570,server,nowait -L <QEMU-share-dir> -d guest_errors -D <guest-error-log>
```

The successful guest command was `1+1;`. QEMU HMP key sequence: `1`, `shift-equal`, `1`, `semicolon`, `ret`. The later parser attempt used `shift-semicolon`, `shift-semicolon`, `semicolon`, `ret`; the resulting guest screen did not show `::;`, so that attempt is invalid for language conclusions.

## Input integrity

The following hashes were recorded before and after the VM run and matched:

| Read-only input | SHA-256 |
|---|---|
| TempleOS v5.03 boot ISO | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper backing image | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |
| Host-side `HELLO.HC` test file (not staged into the helper image for the earlier probe) | `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796` |

Both QCOW2 overlays passed `qemu-img check` with `No errors were found on the image.` Their shutdown SHA-256 values were `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85` each. QEMU was stopped through HMP `quit`; no QEMU process remained afterward.

## Evidence and next gate

Machine-specific commands, raw PPM/PNG captures, input/hash inventories, overlay checks, QEMU arguments/version, and HMP key logs are kept separately under `original-templeos-followup/evidence-local/`. The key screenshots are `parser/parser-recovery.png` (arithmetic result) and `parser/parser-double-colon.png` (failed colon entry). The raw directory intentionally retains the malformed intermediate input captures too; only the results described above are relied on.

Next, reliable guest entry needs a single small syntax fragment that demonstrably contains `::` before parser output can be compared with the earlier error. Separately, a fresh read-overlay run must test one known tiny file through TempleOS `FileRead` and `#include`, with the entered command visibly confirmed before submission. Do not resume model loading or inference until both parser and file-read gates pass.

The user has confirmed TERI is free/open source and will never compete with any AI model. This compatibility diagnostic did not create or change any clean-room corpus and does not alter the existing original-TempleOS inference failure status. No commit or push was made.

## Update (2026-11-29): source trace and bounded `RunFile` check

### Existing parser failure trace

Static review of the full, load-only, and phased probe bundles found no literal `::`. The load-only staging record says the guest-disk readback of `TLMTEST.HC` was exact (10,691 bytes; SHA-256 `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E`). The recorded guest command was `RunFile("C:/TLMTEST.HC");`. Its screenshot shows TempleOS reporting `Undefined identifier at "::"`, but the screenshot gives no source filename/line or surrounding HolyC text. The corresponding QEMU guest-error log is empty. The failure token is therefore observed, but its source context is not identifiable from the retained evidence; no particular statement can be named as the cause.

Read-only artifact hashes checked before this follow-up:

| Artifact | SHA-256 |
|---|---|
| Released clean-room v2 TERIModel export | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |
| Clean-room v2 step-1,000 checkpoint | `B8D586464FDDA7637414FE38DF6F9908C14FC0882681623556AD7EEFB3786D93` |
| `TLMGeneration.HC` | `98131803586CED4E6D01C1E1A36E7E426FC7C03802B0D9199E8A8B5B30CEC274` |
| `TLMModelV1.HC` | `68CC2BC3433ECDFD897B0A05755262581F56F849F4765BA2B7D4FE12F980D0ED` |
| `TLMSha256.HC` | `DD37073FBC2BEBEA2EE2D152405966DCB1AA6FED3D8769567C47439F536D0813` |
| `TLMTokenizer.HC` | `4D3F659850D42A659D7AE0F2FC6B5E3935D69A4D4F0863C6537B6C71446FE169` |

These are read-only hash observations, not guest tests. The clean-room model export is preferred for a future test, but was not loaded because the file-read gate did not pass.

### One fresh-overlay file-read/`RunFile` smoke

One original TempleOS v5.03 guest was booted under QEMU 11.1.3 with TCG, 768 MiB RAM, one vCPU, network disabled, and a fresh QCOW2 overlay. The TempleOS ISO was attached read-only. `Mount;` selected the FAT32 helper disk as `C:`; the screen showed `C FAT32` and returned to `T:/Home`.

The exact command was visibly staged before submission as `RunFile("C:/Hello.HC");`. After Return, TempleOS displayed:

```text
ERROR: File not found: "C:/Hello.HC"
```

This confirms command entry and establishes that this path did not resolve on the mounted volume. It does **not** establish successful file reading, compilation, or `RunFile` execution. The host-side `HELLO.HC` file was not staged into the FAT32 backing image; its hash in the earlier table is for the separate host file, not proof that it existed on `C:`. The backing-image validation documents the helper probe file, and the guest's file-not-found message agrees with the missing HELLO path. No model/checkpoint or TERI source was loaded. No inference was attempted.

The read-only input hashes were identical before and after:

| Input | SHA-256 |
|---|---|
| TempleOS v5.03 ISO | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper backing image | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |
| Host-side `HELLO.HC` | `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796` |

The run overlay hash was `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85` both before and after the VM. `qemu-img check` reported no errors. QEMU was stopped with HMP `quit`; no QEMU or QEMU-NBD process remained. Raw commands, staged/returned screenshots, logs, and before/after inventories are retained under `original-templeos-followup/evidence-local/runfile2/`.

**Gate status at this point:** command entry for this test passed; file-read/`RunFile` did not pass because the requested file was absent from the mounted test volume; parser failure source remains unknown; clean-room v2 inference on original TempleOS remains untested. A later correction is recorded below.

## Update (2026-11-29): staged-file `RunFile` correction

One new FAT32 file was staged to a fresh QCOW2 overlay only. The helper backing image and TempleOS ISO remained read-only. Project-authored `Hello.HC` payload was the 27 ASCII bytes:

```holyc
Print("TERI_FILE_READ_OK");
```

The successful host staging commands were:

```text
qemu-nbd --verbose --shared=1 --bind=127.0.0.1 --port=10995 --format=qcow2 <fresh-overlay.qcow2>
py -3 <local-stage_hello.py> 10995
```

QEMU-NBD version was 11.1.3; it exited after the NBD client disconnected. Python version was 3.13.2. The staging script SHA-256 is `D9619773FBB001B664FB5DC7B60670FF1998D01FED048D7F786B6A04A1BC182D`. Before boot, independent NBD readback verified the FAT32 root directory entry, both FAT copies, cluster chain, file length, and exact payload bytes/hash:

- Directory alias: `HELLO   HC `; directory entry offset 32; first cluster 6; one-cluster chain.
- Directory entry bytes: `48454C4C4F20202048432020000000000000000000000000000006001B000000`.
- File length: 27 bytes; SHA-256 `515A1DE4E3A205CA6FDFFF4B406397945588AD78663D2750347D814763FB4B21`.
- Independent readback: exact; FAT mirrors equal.

One guest boot used original TempleOS v5.03 with QEMU 11.1.3, TCG, 768 MiB, one vCPU, networking disabled, and the ISO read-only. Sanitized command line:

```text
qemu-system-x86_64 -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -drive file=<fresh-overlay.qcow2>,format=qcow2,if=ide,index=0,media=disk -drive file=<TempleOS_v5-03.ISO>,format=raw,if=ide,index=2,media=cdrom,readonly=on -net none -display sdl -monitor tcp:127.0.0.1:4573,server,nowait -L <QEMU-share-dir> -d guest_errors -D <guest-error-log>
```

The guest boot inputs were `n`, Return, `n`, Return; mount inputs were `Mount;`, `c`, Return, Return, `1`, Return, Return. The guest mounted the helper FAT32 volume as `C:`. Before submission, a screenshot visibly showed the exact command `RunFile("C:/Hello.HC");`. After Return, TempleOS displayed:

```text
ERROR: File not found: "C:/Hello.HC"
```

The success marker `TERI_FILE_READ_OK` did not appear. Thus guest command entry passed, but guest path lookup/FileRead and `RunFile` did not pass, despite independent host-side proof of the staged root entry and payload. The captured QEMU guest-error log is empty; the screen capture is the direct failure evidence. No TERI inference source, model, checkpoint, or inference bundle was loaded; no inference was attempted. The result does not establish why TempleOS failed to resolve this entry, and it does not isolate the previous parser error.

### Integrity and closure

Before/after SHA-256 values matched:

| Input | SHA-256 |
|---|---|
| TempleOS v5.03 ISO | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper backing image | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |
| `Hello.HC` host source | `515A1DE4E3A205CA6FDFFF4B406397945588AD78663D2750347D814763FB4B21` |

The fresh overlay hash was `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85` before staging and `F9FD234529003C569A606AB3242F735E42363C90543B69ED8D2F6A92CBDDDB70` after staging and after VM shutdown. `qemu-img check` reported no errors. The VM was stopped via HMP `quit`; QEMU and QEMU-NBD processes and their listening ports were absent afterward. Raw logs, preboot directory/readback evidence, screenshots, commands, and hashes are retained under `original-templeos-followup/evidence-local/hello-read-20261129/`.

**Final gate status:** FAT32 staging and independent host readback passed; command entry passed; original TempleOS did not resolve the verified `C:/Hello.HC` path, so guest file-read/`RunFile` remains a failure. Do not load the clean-room v2 model or attempt inference until this path-lookup failure and the earlier parser-token source context are isolated.

## Update (2026-11-29): uppercase path diagnostic

This single fresh-overlay boot reused the same 27-byte project-authored `Hello.HC` payload and the same FAT32 staging helper. Independent preboot NBD readback again verified the `HELLO   HC ` root entry at offset 32, first cluster 6, one-cluster chain, equal FAT copies, and the exact payload SHA-256 `515A1DE4E3A205CA6FDFFF4B406397945588AD78663D2750347D814763FB4B21`.

Original TempleOS v5.03 was booted under QEMU 11.1.3 with TCG, 768 MiB, one vCPU, network disabled, and a read-only TempleOS ISO. The guest mounted the FAT32 helper disk as `C:`. The only program command was visibly confirmed and submitted exactly as:

```text
RunFile("C:/HELLO.HC");
```

The captured guest screen visibly displayed `TERI_FILE_READ_OK`; no FileRead or parser error appeared. This passes the file-read/`RunFile` smoke for this 27-byte root-level file. It does not validate the TERI model loader, larger source files, inference, token IDs, or logits.

The prior run with the same staged payload/short-name entry but mixed-case path `C:/Hello.HC` returned `File not found`. The contrast with this uppercase-path success, together with the read-only source audit of `CFileNameTo` preserving input case and `FAT32FileFind` comparing that value to the uppercase-decoded 8.3 alias using `StrCmp`, strongly supports a case-sensitive path lookup explanation for the earlier file-not-found. This result is limited to this path and filesystem flow; it does not establish all TempleOS path semantics.

The boot/mount inputs, successful QEMU-NBD staging command, staged entry/payload validation, exact QEMU command line, screenshots, and hashes are retained under `original-templeos-followup/evidence-local/hello-case-20261129/`. Inputs remained unchanged before/after: TempleOS ISO SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`; helper raw SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`; `Hello.HC` SHA-256 `515A1DE4E3A205CA6FDFFF4B406397945588AD78663D2750347D814763FB4B21`. The QCOW2 overlay was `F9FD234529003C569A606AB3242F735E42363C90543B69ED8D2F6A92CBDDDB70` after staging and after VM shutdown. `qemu-img check` reported no errors. QEMU was stopped via HMP `quit`; no QEMU/QEMU-NBD process or listener remained.

No model, checkpoint, or TERI source bundle was loaded. No inference was run. The earlier `Undefined identifier at "::"` parser source context remains unresolved, so model loading is still held.

**Current gate status:** FAT32 staging/readback passed; uppercase guest file lookup and `RunFile` execution passed for this tiny program; mixed-case lookup failed in the preceding run; case sensitivity is strongly supported for this exact test; TERI model loading and original TempleOS inference remain untested.

## Update (2026-11-29): clean-room v2 load/tokenization gate

A single new original TempleOS v5.03 boot tested the released clean-room v2 model export with the unchanged load-only probe. The fresh-overlay FAT32 staging and independent raw readback passed: `TLMTEST HC ` at root offset 32 (10,691 bytes, SHA-256 `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E`) and `MODEL   TER` at offset 64 (690,256 bytes, SHA-256 `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E`). The model bytes match the released `TERI-cleanroom-v2.teri` export. Independent readback confirmed valid FAT chains and equal mirrors.

The guest mounted `C:`. The exact uppercase command `RunFile("C:/TLMTEST.HC");` was visibly confirmed before Return. After submission, TempleOS displayed its debugger with an `Invalid Opcode` fault and register dump. No file-read, SHA, weight-decode, model-load, or tokenizer markers appeared. The guest-error log is empty. The screen provides no source token/line; the earlier `Undefined identifier at "::"` remains unexplained. This run therefore failed before model loading or tokenization. No token IDs, logits, or forward inference were generated. This specifically tests the **clean-room v2** export; the earlier failure document remains historical evidence for the separate TERRY v0.0.3 run.

Original ISO hash remained `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`; helper raw hash remained `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. The fresh overlay hash matched pre/post VM at `9A39A1863D37EA4CD352DDCAC7389DD82BFE9A13DC26EF5A06A5BBE1E3E16D69`, and `qemu-img check` reported no errors. QEMU exited through HMP `quit`; no QEMU/QEMU-NBD process or listener remained.

Full commands, hashes, independent FAT verification, screenshots, and logs are in `experiments/original-templeos-cleanroom-v2-load-2026-11-29/REPORT.md` and that run's `load-only/evidence/` directory. The staged and source files, ISO, raw backing disk, checkpoint, archive, and previous evidence were preserved. No commit/push.

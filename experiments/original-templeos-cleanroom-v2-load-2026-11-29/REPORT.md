# Original TempleOS clean-room v2 load/tokenization gate

Date: 2026-11-29
Status: **Failed before a model-load marker; no token IDs or logits verified.**

## Scope and outcome

One fresh QCOW2 overlay was made over the preserved FAT32 helper raw image. The unchanged load-only HolyC bundle and released clean-room v2 TERIModel export were staged under the expected uppercase FAT aliases, independently read back and hash-checked, then tested in original TempleOS v5.03 under QEMU 11.1.3. The guest mounted the helper volume as `C:`. The exact uppercase command `RunFile("C:/TLMTEST.HC");` was visibly present before submission. After submission, the guest entered the TempleOS debugger and displayed `Invalid Opcode` with a register dump. No `MODEL_STAGE_FILE_READ_OK`, SHA, weight-decode, model-load, or tokenizer marker appeared. The guest-error log is empty. The screenshot does not identify a source token/line, so this run does not isolate the earlier `Undefined identifier at "::"` report.

This is a failed original TempleOS load/tokenization attempt using **clean-room v2**, distinct from the earlier historical TERRY attempt and from Aiwnios. No forward function was included or attempted. No generated token IDs, logits, or inference were verified.

## Artifacts and integrity

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Clean-room v2 export, source | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |
| Staged `MODEL.TER` | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` |
| Unchanged load-only `TLMTEST.HC` | 10,691 | `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E` |
| Staging helper copy | 6,920 | `64A554B196B50873530A5DA0B5653C339F0883BDDA34BDC792316B965E68DACE` |
| TempleOS v5.03 ISO | 17,346,560 | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` |
| FAT32 helper backing raw | 67,108,864 | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` |

An independent verifier read the converted fresh overlay as raw FAT32 data. It confirmed equal FAT mirrors, root entries at offsets 32 and 64, aliases `TLMTEST HC ` and `MODEL   TER`, valid chains of 21 and 1,349 clusters, exact file sizes, and exact payload SHA-256 values above. Staging and QEMU wrote only to this fresh overlay. ISO and backing raw hashes were unchanged after the run.

The overlay SHA-256 matched before and after the VM: `9A39A1863D37EA4CD352DDCAC7389DD82BFE9A13DC26EF5A06A5BBE1E3E16D69`. `qemu-img check` reported `No errors were found on the image.` QEMU was stopped via HMP `quit`; no QEMU/QEMU-NBD process or listener remained.

## Commands and versions

Host: Windows PowerShell, Python 3.13.2. QEMU, qemu-img and qemu-nbd: 11.1.3. Original TempleOS booted from the ISO with TCG, one vCPU, 768 MiB, networking disabled. The ISO was read-only. Staging and image commands ran with working directory `.\experiments\original-templeos-cleanroom-v2-load-2026-11-29\load-only\evidence\qemu-guest.log
```

Guest boot keys were `n`, Return, `n`, Return. Mount keys were `Mount;`, `c`, Return, Return, `1`, Return, Return. The program command was typed using HMP key events, visibly checked in `load-only/evidence/before-submit.png`, then submitted with Return:

```holyc
RunFile("C:/TLMTEST.HC");
```

HMP captured the post-submit display in `load-only/evidence/after-runfile.png`. That image shows the debugger `Invalid Opcode` fault; it shows no model or tokenizer markers. `load-only/evidence/qemu-guest.log` and `load-only/evidence/qemu.stderr.log` are both 0 bytes. The exact QEMU argument vector is also preserved as `load-only/evidence/qemu-args.json`.

## Remaining gate

The tiny-file uppercase `RunFile` smoke passed in the prior run, and this run independently passed host staging/readback for both files. The model bundle itself failed at the guest parse/execute boundary before any load markers. The original `::` source context is still unknown. A future change must first isolate and repair that HolyC compatibility failure; only then can loader/tokenizer markers and token IDs be evaluated. This attempt does not authorize a forward/logit test or establish model inference on original TempleOS.

Evidence is retained under this run directory. No source, ISO, base disk, checkpoint, archive, prior run, or LARI workspace was modified. No commit or push was made.

Guest input record (HMP `sendkey` sequence, captured in `REPORT.md`):

```text
boot: n ret n ret
mount: shift-m o u n t semicolon ret
select mounted FAT32 volume: c ret ret 1 ret ret
RunFile text before submission: shift-r u n shift-f i l e shift-9 shift-apostrophe shift-c shift-semicolon slash shift-t shift-l shift-m shift-t shift-e shift-s shift-t dot shift-h shift-c shift-apostrophe shift-0 semicolon
submit: ret
shutdown: HMP quit
```

## Post-run path-casing correction — 2026-11-29

A later minimal original-TempleOS test exposed a host-input mistake in the HMP key sequence. The recorded sequence shifted only the first `T` in `TLMTEST.HC`; the remaining letters were plain keys, so the actual guest path was mixed-case `C:/Tlmtest.HC`, while the staged FAT 8.3 alias is uppercase `TLMTEST HC `. Original TempleOS returned `File not found` for that mixed-case spelling and successfully executed the same minimal fixture when every filename letter was entered with matching case. See `../original-templeos-exefile2-minimal-fixture-2026-11-29/REPORT.md`.

Accordingly, this load attempt does not show that TempleOS read or parsed the 10,691-byte source bundle. The likely immediate failure is the mismatched file path; the subsequent `Invalid Opcode` at RIP `0x3` is consistent with `RunFile` continuing to `LastFun` after its caught include error, but that causal chain is not directly proven by the capture. The earlier wording that placed the fault within bundle source processing is withdrawn. No model-load or inference result was obtained.

# Original TempleOS clean-room v2 boundary probe

**Date:** 2026-11-29  
**Status:** **The EOF marker did not appear. The run faulted before establishing that the guest finished processing the bundle. No model-load marker, model read, forward pass, token IDs, or logits were verified.**

## Scope and result

One guest boot of original TempleOS v5.03 used the unchanged read-only ISO, the same QEMU TCG configuration as the preceding load attempt, and a fresh QCOW2 overlay over the unchanged FAT32 helper base. The 10,691-byte source from the preceding run was copied byte-for-byte; the only appended bytes were:

```holyc
Print("PROBE_FILE_PARSE_DONE");
```

The earlier source prefix still hashes to `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E`. The guest was visibly at the prompt with the exact uppercase command `RunFile("C:/TLMTEST.HC");` before submission. After submission it displayed TempleOS debugger fault `Fault:0x06 Invalid Opcode`, `Err Code:00000000`, and `RIP:0000000000000003` with a register dump. No `PROBE_FILE_PARSE_DONE`, `PROBE_STAGE_START`, or later load marker is visible.

Under the audited boundary interpretation, this run did not reach the appended end-of-file statement. It therefore places the failure before that boundary, during earlier source processing/execution; it still does not identify the exact statement or establish guest-side reading of the source or model. Stop here. No training or forward pass was attempted.

## Integrity

| Item | Bytes | SHA-256 | Before/after |
|---|---:|---|---|
| Source bundle plus required marker | 10,724 | `CEFA460E2B2BBF3A5074E136BFE79717B58C472911C6FFF536F6EBC5160FB297` | Same |
| Original source prefix (first 10,691 bytes) | 10,691 | `CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E` | Exact match |
| Clean-room v2 `MODEL.TER` | 690,256 | `AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E` | Same |
| TempleOS v5.03 ISO | 17,346,560 | `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` | Same |
| FAT32 helper backing raw | 67,108,864 | `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695` | Same |
| Fresh QCOW2 overlay | 1,245,184 | `F2E8879BCBFD54993923DCF40E757BEB6860DD1BFF7DE005CC49FD92098C01A1` | Same |

The independent overlay readback confirmed equal FAT mirrors and byte-exact staged aliases `TLMTEST HC ` (10,724 bytes) and `MODEL   TER` (690,256 bytes). `qemu-img check` before and after the VM reported no errors. The overlay hash did not change during the VM. Hash records are in `evidence/hashes-before-vm.json` and `evidence/hashes-after-vm.json`.

## Commands and versions

Host: Windows PowerShell, Python 3.13.2; QEMU/qemu-img/qemu-nbd 11.1.3. QEMU HMP banner also reported 11.1.3.

Fresh overlay and isolated FAT staging:

```text
qemu-img create -f qcow2 -F raw -b .\experiments\original-templeos-cleanroom-v2-boundary-2026-11-29\boundary\helper-overlay.qcow2
py -3 tools\stage-model-and-bundle.py 10998
qemu-img convert -f qcow2 -O raw helper-overlay.qcow2 evidence\overlay-readback.raw
py -3 evidence\verify-boundary-overlay.py evidence\overlay-readback.raw
```

QEMU used `-machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d`, IDE overlay at index 0, the read-only TempleOS ISO at index 2, `-net none`, SDL display, HMP at `127.0.0.1:10999`, and guest-error logging. The complete argument vector is `evidence/qemu-args.json`. One initial process launch failed before the guest booted because PowerShell split the two `-drive` values; that startup error is preserved in `evidence/qemu-launch-failure.txt`. The corrected vector above launched the single guest boot.

HMP guest input: boot `n ret n ret`; mount `shift-m o u n t semicolon ret`, select the helper volume with `c ret ret 1 ret ret`; type and capture `RunFile("C:/TLMTEST.HC");`; then submit with `ret`. The pre-submit screen is `evidence/before-submit-end.png`; the post-submit screen is `evidence/after-submit.png`. The guest key sequence record is `evidence/guest-input-sequence.txt`.

The VM was sent HMP `quit`. Final process and listener checks found no QEMU/QEMU-NBD process and no listener on ports 10998 or 10999. QEMU guest-error and stderr logs are empty. No prior run, base disk, ISO, checkpoint, archive, or LARI workspace was changed. No commit or push was made.

## Post-run path-casing correction — 2026-11-29

A later minimal original-TempleOS test exposed a host-input mistake in the HMP key sequence. The recorded sequence shifted only the first `T` in `TLMTEST.HC`; the remaining letters were plain keys. Thus the submitted path was mixed-case `C:/Tlmtest.HC`, not the uppercase staged FAT alias `TLMTEST HC `. Original TempleOS returned `File not found` for the mixed-case spelling and successfully executed a minimal source when every filename letter matched the uppercase alias. See `../original-templeos-exefile2-minimal-fixture-2026-11-29/REPORT.md`.

The absent EOF marker in this run therefore does not establish that TempleOS read, parsed, or began executing the instrumented TERI bundle. The likely immediate failure is the mismatched file path. The follow-on `Invalid Opcode` at RIP `0x3` is consistent with `RunFile` continuing to `LastFun` after its caught include error, but the saved capture cannot prove that causal chain. The earlier statement placing the fault inside bundle source processing is withdrawn. No model read, load, tokenizer, forward pass, token ID, or logit result was obtained.

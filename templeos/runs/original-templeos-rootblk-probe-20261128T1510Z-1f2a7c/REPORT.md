# Original TempleOS fixed-root-block probe

**Run:** `original-templeos-rootblk-probe-20261128T1510Z-1f2a7c`  
**Date:** 2026-11-28  
**Outcome:** the preflight succeeded; the single helper invocation read the one 2 KiB root block at LBA 96, but did not find the exact `HELLO.HC;1` directory record. No file payload was read.

## Setup and boundaries

TempleOS 5.03 ran under QEMU 11.1.3 with TCG and `-net none`. The original TempleOS ISO and Joliet ISO were attached with `readonly=on`. The only writable QEMU device was this fresh QCOW2 overlay, backed by the unchanged FAT32 raw helper image. There were no guest format, partition, or media-write commands.

The 1,273-byte helper calls `DskCacheInvalidate(Let2Drv('U'))`, prints filesystem/root/sector fields, requires only `dv->spc==4`, and then calls exactly `BlkRead(dv,dir,96,4)`. It does not calculate an address from `dv->root_clus`. It scans only those 2,048 bytes for a 20-byte UCS-2BE filename `HELLO.HC;1`; if found it checks the record's little-endian extent and size are each 25. It does not read the file extent or payload. Host source is `ISOPROBE.HC`; its prefix and SHA-256 are checked in `evidence/helper-overlay-stage-validation.json`.

The host Joliet parse for the identical image hash is copied to `evidence/host-joliet-parse.json`; it records the expected root extent 24, logical block size 2,048 bytes, and file extent/size 25. Four 512-byte device sectors starting at 96 correspond to that root block.

## Guest sequence and results

At `T:/Home>`, `Mount;` was entered uppercase and captured before submission. C was mounted from ATARep device 1, the QEMU primary IDE hard disk, partition 1; it appeared as FAT32. U was mounted from ATARep device 3, the secondary IDE ATAPI CD at base0 `0x170`, base1 `0x374`, unit 1; it appeared as ISO9660 ATAPI.

The exact read-only helper preflight is in `evidence/preflight-command.txt` and its pre-submission screenshot is `evidence/preflight-staged-zoom.png`. It returned the expected `SIZE=1273 PREFIX=U0 IsoProbe()`; see `evidence/preflight-result.png`.

The only `RunFile` invocation was `RunFile("C:/ISOPROBE.HC");`; it was captured before Return in `evidence/runfile-staged.png`. Output in `evidence/runfile-result.png`:

```text
ISO_META fs=3 root=220000 spc=4
HELLO_RECORD_NOT_FOUND
```

`root` is printed with `%X`, so the displayed value is hexadecimal (`0x220000`). The helper printed the field for diagnosis but did not use it to select the read address. `spc` passed its guard, and because the result was `HELLO_RECORD_NOT_FOUND` rather than `ISO_ROOT_READ_FAIL`, the fixed block read and scan completed. This did not verify a directory entry and did not read any payload. The single attempt stopped here.

## Shutdown and integrity

QEMU was closed with HMP `quit`; PID 28092 is absent. `evidence/qemu-shutdown-status.txt` records `PROCESS_ABSENT`. Pre/post hash comparison in `evidence/input-hashes-after-qemu.json` reports every input and overlay unchanged:

- Original TempleOS ISO, 17,346,560 bytes: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`
- Joliet ISO, 53,248 bytes: `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`
- FAT32 raw backing, 67,108,864 bytes: `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`
- Helper source, 1,273 bytes: `EB2E87B3C3E87221F416F5469D3628CB3CB5A141AF6D40E7B0D80E56B6C78C2C`
- QCOW2 overlay, 393,216 bytes: `65CA727EE5377143D08330347DE446578E32B34CAF1D8424D59E61B651629354`

The helper was staged and host-readback verified in the QCOW2 overlay before launch; `qemu-img check` reported no errors. See `evidence/qcow2-info-after.json` and `evidence/screenshot-hashes.json` for final image metadata and screenshot digests.

## Commands and evidence

- `evidence/qemu-command.txt`, `evidence/qemu-run-mode.txt`: exact QEMU invocation and protection settings
- `evidence/helper-overlay-stage-validation.json`, `evidence/qcow2-check-before-qemu.txt`: staged helper readback and overlay validation
- `evidence/preflight-command.txt`, `evidence/preflight-keymap.txt`: exact preflight source and key sequence
- `evidence/runfile-command.txt`, `evidence/runfile-keymap.txt`: exact one-shot helper invocation
- `evidence/*.png`: boot, prompt-by-prompt mounts, staged commands, and result captures
- `evidence/input-hashes-before-qemu.json`, `evidence/input-hashes-after-qemu.json`: before/after hashes
- `tools/stage-helper-in-overlay.py`, `tools/type-preflight.py`, `tools/type-runfile.py`, `tools/hmp.py`, `tools/sendkeys.py`, `tools/capture.py`: run helpers

This is one bounded raw root-block probe. The observed `HELLO_RECORD_NOT_FOUND` output shows only that the helper reached its scan and did not match a record. It does not prove that `BlkRead` filled the buffer: pinned `Kernel/BlkDev/DskBlk.HC` initializes `res=TRUE` and its catch path does not change that value before return (lines 33-34, 63-66). The buffer contents and data arrival in that attempt are unproven. It does not establish readable Joliet file support or payload access. No further attempt was made.


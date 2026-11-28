# Original TempleOS root initialization probe

**Run:** `original-templeos-rootinit-probe-retry-20261128T1430Z-7a93c1`  
**Date:** 2026-11-28  
**Outcome:** preflight succeeded; the one helper `RunFile` stopped at its metadata guard. The probe did not read the Joliet root block or the source payload.

## Setup and integrity boundary

TempleOS 5.03 ran under QEMU 11.1.3 with TCG and `-net none`. The original TempleOS ISO and Joliet ISO were attached explicitly read-only. The only writable QEMU device was this run's fresh QCOW2 overlay backed by the verified FAT32 raw helper image. There were no guest format, partition, or media-write commands. The helper's raw-block read is after a guard requiring `root_clus==24` and `spc==4`; on mismatch it prints and returns before `BlkRead`.

Host staging wrote the 1,273-byte helper only into the fresh QCOW2 overlay via qemu-nbd. `evidence/helper-overlay-stage-validation.json` records exact overlay readback and hash. `evidence/qcow2-check-before-qemu.txt` reports no image errors. `evidence/host-joliet-parse.json` is the prior host parse for the same Joliet image hash, confirming the expected root record and payload layout.

## Guest sequence and result

At `T:/Home>`, uppercase `Mount;` was captured before Return. C was assigned to ATARep device 1, the primary IDE hard disk (the helper overlay), partition 1, then listed as FAT32. A second `Mount;` assigned U to ATARep device 3, the secondary IDE ATAPI CD at base0 `0x170`, base1 `0x374`, unit 1; U was listed as ISO9660 ATAPI. Screenshots capture each prompt and selected device.

The exact preflight command, captured before submission, is in `evidence/preflight-command.txt`:

```holyc
I64 n=0;U8 *p=FileRead("C:/ISOPROBE.HC",&n);Print("SIZE=%d ",n);if(p&&n>=13)Print("PREFIX=%c%c%c%c%c%c%c%c%c%c%c%c%c",p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8],p[9],p[10],p[11],p[12]);if(p)Free(p);
```

The guest printed the expected result: `SIZE=1273 PREFIX=U0 IsoProbe()` (TempleOS then appended its elapsed-time/status display). See `evidence/preflight-result.png`.

The sole `RunFile` command was `RunFile("C:/ISOPROBE.HC");`, staged and captured in `evidence/runfile-staged.png` before Return. Its output was:

```text
ISO_META fs=3 root=220000 spc=4
ISO_META_MISMATCH
```

The helper prints these fields with `%X`, so `root=220000` is hexadecimal (`0x220000`), not the expected `0x18`/24. `spc=4` matched. The mismatch guard returned before any `BlkRead`; therefore this run did not verify the Joliet root directory record or read any payload. No second helper invocation was made. Exact result is captured in `evidence/runfile-result.png` and enlarged in `evidence/runfile-result-zoom.png`.

## Shutdown and hashes

QEMU was closed with HMP `quit`. PID 32332 is absent; `evidence/qemu-shutdown-status.txt` records `PROCESS_ABSENT`. `evidence/input-hashes-after-qemu.json` compares pre/post hashes and reports all unchanged:

- TempleOS ISO, 17,346,560 bytes: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`
- Joliet ISO, 53,248 bytes: `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`
- Raw FAT32 backing image, 67,108,864 bytes: `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`
- `ISOPROBE.HC`, 1,273 bytes: `7D7211B675F0431CA5C55C6C582CC091B44C781B742BBDF2586452A952651197`
- Fresh QCOW2 overlay, 393,216 bytes: `E53E49FE8DE69CAF29B1FD02292C71EA224C876A83F565116069E5327E91CB2A`

The unchanged overlay hash also indicates QEMU made no guest-visible writes during the run. See `evidence/qcow2-info-after.json` and `evidence/screenshot-hashes.json` for metadata and screenshot digests.

## Commands and evidence

- `evidence/qemu-command.txt` and `evidence/qemu-run-mode.txt`: exact TCG launch, read-only CDs, writable disposable overlay, no network
- `evidence/preflight-command.txt`, `evidence/preflight-keymap.txt`: exact preflight and key sequence
- `evidence/runfile-command.txt`, `evidence/runfile-keymap.txt`: exact single `RunFile` call
- `evidence/*.png`: boot, Mount prompts/selections, staged commands, and results
- `evidence/input-hashes-before-qemu.json`, `evidence/input-hashes-after-qemu.json`: input and overlay hashes
- `tools/stage-helper-in-overlay.py`, `tools/type-preflight.py`, `tools/type-runfile.py`, `tools/hmp.py`, `tools/sendkeys.py`, `tools/capture.py`: run helpers

This is a bounded negative result for the helper's expected-root guard. It does not establish generic TempleOS Joliet access or a successful raw directory read. Any further diagnosis would need a separately authorized run targeting why the mounted ATAPI drive reports root `0x220000` while sector size is 4.

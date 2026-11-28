# Root init probe: original TempleOS

**Run:** `original-templeos-rootinit-probe-20261128T140146Z-f91aba`  
**Date:** 2026-11-28  
**Result:** stopped at the single preflight command's HolyC parse error. No `RunFile` call, `BlkRead`, or Joliet directory-record check occurred.

## Scope and protections

This was original TempleOS 5.03 under QEMU TCG. Network was disabled with `-net none`. The TempleOS ISO and Joliet test ISO were attached with `readonly=on`. The helper FAT32 raw image was used only as the QCOW2 backing image; the guest saw the fresh QCOW2 overlay. No guest format, partition, or file-write command was issued. The only guest command submitted after mounting was a read-only `FileRead` preflight.

The first launch attempt kept the overlay read-only and QEMU exited before boot with `Block node is read-only`; see `evidence/qemu-command-readonly-overlay-failed.txt` and `evidence/qemu-stderr-readonly-overlay.txt`. The single corrected startup used a writable disposable overlay because QEMU rejected the read-only overlay, while both CD images remained read-only. This is recorded in `evidence/qemu-command-attempt2.txt` and `evidence/qemu-run-mode-attempt2.txt`.

## Exact guest sequence

Mounting was done interactively, one prompt at a time:

- At `T:/Home>`, entered uppercase `Mount;` and verified it on screen before Return.
- Selected C, partition 1, probed, and selected ATARep device 1: QEMU primary IDE hard disk (0x1F0/0x3F6, unit 0). The guest listed C as FAT32.
- Re-entered `Mount;`, selected U, probed, and selected ATARep device 3: secondary IDE ATAPI CD (0x170/0x374, unit 1). The guest listed U as ISO9660 ATAPI.
- Returned to `T:/Home>` and staged the following exact preflight command. It was captured before submission in `evidence/filecheck-screen-now.png` and stored as text in `evidence/filecheck-command.txt`:

```holyc
I64 n=0;U8 *p=FileRead("C:/ISOPROBE.HC",&n);if(p&&n==1273){*(p+13)=0;Print("SIZE=%d PREFIX=%s",n,p);}else Print("SIZE=%d PREFIX_TOO_SHORT",n);if(p)Free(p);
```

The command was submitted once. The resulting screen shows a HolyC compiler parse error at `else` (`Error at "else"`); see `evidence/filecheck-result.png` and the enlarged `evidence/filecheck-result-zoom.png`. The guest therefore did not establish the helper's size or prefix. Per the stopping rule, `RunFile("C:/ISOPROBE.HC");` was not invoked, and no ISO probe or guest block read was attempted.

## Shutdown and integrity

QEMU was stopped using HMP `quit`. PID 33276 is absent; `evidence/qemu-shutdown-status.txt` records `PROCESS_ABSENT`. The pre/post SHA-256 comparison in `evidence/input-hashes-after-qemu.json` reports unchanged hashes for the original TempleOS ISO, Joliet ISO, raw FAT32 backing image, helper source, and QCOW2 overlay. The raw backing image remains 67,108,864 bytes and has SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.

- Original TempleOS ISO (17,346,560 bytes): `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`
- Joliet ISO (53,248 bytes): `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`
- Helper `ISOPROBE.HC` (1,273 bytes): `7D7211B675F0431CA5C55C6C582CC091B44C781B742BBDF2586452A952651197`
- QCOW2 overlay (393,216 bytes): `E53E49FE8DE69CAF29B1FD02292C71EA224C876A83F565116069E5327E91CB2A`

QEMU after-state metadata is in `evidence/qcow2-info-after.json`; screenshot SHA-256s are in `evidence/screenshot-hashes.json`.

## Evidence and commands

- `evidence/qemu-command-readonly-overlay-failed.txt`, `evidence/qemu-stderr-readonly-overlay.txt`: preserved startup failure
- `evidence/qemu-command-attempt2.txt`, `evidence/qemu-run-mode-attempt2.txt`: corrected TCG launch, CDs read-only, no network
- `evidence/filecheck-command.txt`, `evidence/filecheck-keymap.txt`: exact guest command and key sequence
- `evidence/*-attempt2.png`: boot, prompt-by-prompt mount, staged preflight, result and shutdown captures
- `tools/hmp.py`, `tools/sendkeys.py`, `tools/capture.py`, `tools/type-filecheck.py`: local interaction/capture helpers used for this run
- `evidence/input-hashes-before-qemu.json`, `evidence/input-hashes-after-qemu.json`: integrity comparison

## Interpretation / next safe step

This run confirms that Mount assigned C to the disposable FAT32 helper volume and U to the intended secondary ATAPI CD. It does not confirm helper-file readability or Joliet access: the only submitted command failed at parse time. The smallest next step, if authorized later, is to correct the preflight syntax in a fresh run and stop after its one size/prefix result unless it exactly matches 1,273 bytes and `U0 IsoProbe()`. No further guest attempt was made here.

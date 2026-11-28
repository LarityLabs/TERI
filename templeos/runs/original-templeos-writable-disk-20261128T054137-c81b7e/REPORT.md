# Original TempleOS disposable disk follow-up

- Date: 2026-11-28 (America/New_York)
- Guest: original TempleOS 5.03 from the supplied ISO, separate from Aiwnios.
- QEMU: 11.1.3; machine `pc`, TCG, 768 MiB RAM, one CPU, `-snapshot`, `-net none`.
- ISO SHA-256: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- New disposable raw disk: 134,217,728 bytes (128 MiB); created zero-filled. Pre-run SHA-256 `254BCC3FC4F27172636DF4BF32DE9F107F620D559B20D760197E452B97453917`. Post-run SHA-256 is identical. The base image is unchanged; with `-snapshot`, guest writes use a temporary overlay, so the base hash does not establish whether in-guest writes happened.

## Device and format sequence

The pinned TempleOS V5.03 source guided this staged retry. After `DskPrt;`, the guest displayed `Mount Drives`; I sent `c` and waited for the next prompt before continuing. It explicitly asked `Partition Num (Default=All)`, then offered hardware probing. ATARep listed dev 1 as `Hard Drive ATA Primary IDE`, Base0 `0x01F0`, Base1 `0x03F6`, Unit 0; dev 2 was the secondary ATAPI CD/DVD. I selected dev 1 and then confirmed `Reformat WHOLE drive?`.

The partition plan displayed a single `Drive C:0003EC10 Primary` partition, with no additional partition. The disk was the run's sole ATA hard disk (`ide0-hd0`) in `hmp-device-1.txt`/`hmp-format-completion.txt`, and QEMU `info block` tied it to this run's raw path. I accepted the visible `ARE YOU Sure?` prompt for that plan. Afterward, the guest display changed to a blue task/status pane while a `T:/Home>` shell prompt remained partly visible. I could not verify from the display that RedSea formatting completed or that `C:` mounted successfully.

I sent a read-only `DrvRep;` probe, but it did not appear in a clear, readable guest prompt. I then staged the keys for `Ed("C:/HelloWorld.HC");` but did not press Return because the command was not visibly present in the prompt. No `HelloWorld.HC` was opened or saved, and no compile/run was attempted. The original ISO remained read-only through QEMU snapshot mode. The only modified evidence is in this run directory; the prior run and shared docs/source were left alone.

## Exact QEMU command

The full command line is in `command.txt`; it was:

```powershell
"D:\TERI\toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe" -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -cdrom "D:\TERI\templeos\iso\TempleOS_v5-03.ISO" -drive "file=D:\TERI\templeos\runs\original-templeos-writable-disk-20261128T054137-c81b7e\disposable-128MiB.raw,format=raw,if=ide,index=0" -snapshot -net none -display sdl -monitor tcp:127.0.0.1:4449,server,nowait -L "D:\TERI\toolchain\msys64\ucrt64\share\qemu" -d guest_errors -D "D:\TERI\templeos\runs\original-templeos-writable-disk-20261128T054137-c81b7e\qemu-guest.log"
```

## Preserved evidence

- `command.txt`, `pre-run-disk.txt`, `shutdown.txt`, `qemu.pid`, `qemu-guest.log`
- HMP transcripts: `hmp-boot.txt`, `hmp-boot-answers.txt`, `hmp-typed-dskprt.txt`, `hmp-dskprt-warning.txt`, `hmp-after-y.txt`, `hmp-selected-c.txt`, `hmp-partition-default.txt`, `hmp-probe-result.txt`, `hmp-device-1.txt`, `hmp-device-selected.txt`, `hmp-reformat-confirmed.txt`, `hmp-primary-partition.txt`, `hmp-partition-plan.txt`, `hmp-format-completion.txt`, `hmp-post-format.txt`, `hmp-drvrep-typed.txt`, `hmp-drvrep-result.txt`, `hmp-after-esc.txt`, `hmp-ed-command-typed.txt`
- Screenshots and raw PPM captures: `boot`, `shell`, `typed-dskprt`, `dskprt-warning`, `after-y`, `selected-c`, `partition-default`, `probe-result`, `device-1`, `device-selected`, `reformat-confirmed`, `primary-partition`, `partition-plan`, `formatted`, `post-format-check`, `drvrep-typed`, `drvrep-result`, `after-esc`, and `ed-command-typed` (`.png` and `.ppm` where captured)
- `disposable-128MiB.raw`

QEMU received HMP `quit`; afterward port 4449 was no longer listening and the QEMU process was gone. `shutdown.txt` records the unchanged base disk size and hash.

# Original TempleOS writable secondary disk attempt

- Date: 2026-11-28 (America/New_York)
- Guest: original TempleOS 5.03 booted from the supplied ISO; this is not Aiwnios.
- QEMU: 11.1.3; TCG, 768 MiB RAM, one virtual CPU, `-snapshot`, `-net none`.
- ISO: `D:\TERI\templeos\iso\TempleOS_v5-03.ISO`, SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Disposable disk: `disposable-128MiB.raw`, 134,217,728 bytes. Pre-run SHA-256 `254BCC3FC4F27172636DF4BF32DE9F107F620D559B20D760197E452B97453917`; post-run hash is identical. It was created as a zero-filled raw image in this run directory.

## Documentation and source basis

The TempleOS installation guide says `Mount()` is used for a partitioned drive and `DskPrt('C')` is used when the drive is not partitioned. It warns that `DskPrt` erases/repartitions the selected drive, and explains that `Fmt` formats a selected partition. The official V5.03 source at pinned commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` confirms that `DskPrt` calls `Mount(TRUE)` for an unmounted whole drive, then partitions and formats it; `Fmt` dispatches to `RedSeaFmt` for RedSea. The warning was accepted only after attaching a newly created disposable disk, verified by QEMU's `info block` output.

- [TempleOS installation guide](https://templeos.info/Wb/Doc/Install.DD.HTML)
- [Pinned Mount.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC)
- [Pinned DskPrt.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/DskPrt.HC)
- [Pinned DskFmt.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskFmt.HC)
- [Pinned FileSysRedSea.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/FileSysRedSea.HC)
- [Pinned DskAddDev.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskAddDev.HC)

## Exact launch and guest actions

The complete QEMU launch line is in `command.txt`. In brief, it ran:

```powershell
"D:\TERI\toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe" -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -cdrom "D:\TERI\templeos\iso\TempleOS_v5-03.ISO" -drive file="D:\TERI\templeos\runs\original-templeos-writable-disk-20261128T052216-f6c2a1\disposable-128MiB.raw",format=raw,if=ide,index=0 -snapshot -net none -display sdl -monitor tcp:127.0.0.1:4448,server,nowait -L "D:\TERI\toolchain\msys64\ucrt64\share\qemu" -d guest_errors -D "D:\TERI\templeos\runs\original-templeos-writable-disk-20261128T052216-f6c2a1\qemu-guest.log"
```

QEMU HMP actions: `sendkey n`, `sendkey ret` (decline install); `sendkey n`, `sendkey ret` (decline tour); type `DskPrt;` and press Return; accept its documented warning with `sendkey y`, `sendkey ret`; at the `Mount Drives` letter prompt send `sendkey c`, `sendkey ret`. The final visible guest state is captured in `end-state.png`. The guest returned to the shell and did not display a discernible ATA port/device selection or partition-size prompt. `info block` identified the single writable guest disk as `ide0-hd0` backed by this run's disk image and the ISO as read-only `ide1-cd0`; output is preserved in `hmp-device.txt`.

I stopped at this point. No partition format was confirmed, no `HelloWorld.HC` file was written to the disk, and no compile/run was attempted. Because the guest command did not expose the expected device prompts, entering a port or continuing into formatting would have required guessing. The next safe step is a separately authorized follow-up that inspects the guest's `Mount(TRUE)` prompt sequence and ATA device detection with the same disposable-disk restriction before sending any partition/format confirmation.

QEMU was asked to exit with HMP `quit`. The monitor port was no longer listening afterward. The post-run disk SHA-256 matched the pre-run SHA-256. The original ISO was launched in snapshot mode and was not changed. `qemu-guest.log` is empty; HMP/device evidence and screenshots are preserved alongside this report.

## Artifacts

- `command.txt`, `pre-run-disk.txt`, `hmp-device.txt`, `hmp-setup.txt`, `hmp-dskprt.txt`, `hmp-end.txt`
- `qemu-guest.log`, `qemu.pid`
- `boot.png`, `setup.png`, `dskprt-warning.png`, `mount-dialog.png`, `ata-dialog.png`, `end-state.png` (QEMU screenshots; corresponding `.ppm` captures retained)
- `disposable-128MiB.raw`

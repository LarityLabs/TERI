# Pinned ISO helper via FAT32 overlay diagnostic

- Date: 2026-11-28 (America/New_York).
- Guest: original TempleOS 5.03 from the supplied ISO; not Aiwnios.
- Scope: transient in-memory helper loading. This does not establish stock ISO filesystem support.

## Pinned source and transfer image

Only `Kernel/BlkDev/FileSysISO.HC` was fetched from commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. Exact URL, byte size (5,420), and SHA-256 `B3BBC53EDAB277F779769A051BCA12439E7E7080D5915FA05551436DE666853E` are in `source-fetch.txt`. The source remains under this disposable run directory and was not added to training or publication inputs.

No installed FAT32 formatter was available. `tools/build_fat32.py` created a 64 MiB MBR image. The independent `tools/validate_fat32_independent.py` parser verified MBR type 0x0C, one FAT32 partition starting at LBA 2048, 127,006 clusters, equal FAT copies, and the `FILESYSI.HC` root entry plus its 11-cluster file chain. Host readback recovered all 5,420 payload bytes and matched the pinned source SHA-256. Validation was repeated after QEMU; see `fat32-validation-after-qemu.log` and `fat32-independent-validation.json`.

## QEMU startup and storage protection

QEMU 11.1.3, machine `pc`, 768 MiB, one vCPU, TCG, and `-net none` were used.

- Attempt 1 attached the helper raw disk and both CDs with `readonly=on` plus `-snapshot`. It exited before a guest window with `Block node is read-only`.
- Attempt 2 kept all `readonly=on` flags and omitted `-snapshot`; it returned the same error before a guest window.
- Attempt 3 used a new QCOW2 overlay backed by `helper-fat32.raw` for IDE disk 0, omitted `-snapshot`, and kept the original TempleOS ISO and Joliet CD explicitly read-only. `hmp-info-block-attempt3.txt` confirms both CDs are `read-only` and the helper disk's backing file is the validated raw image. QEMU opened successfully. No guest write, format, or partition command was issued. The raw backing image hash remained unchanged; the overlay hash also remained unchanged through shutdown.

All three command lines and launch errors/status are preserved separately: `command-attempt1-with-snapshot.txt`, `command-attempt2-readonly-no-snapshot.txt`, `command-attempt3-overlay.txt`, `qemu-launch-attempt1.txt`, `qemu-launch-attempt2.txt`, `qemu-attempt2-stderr.txt`, and `qemu-attempt3-stderr.txt`.

## Guest sequence and outcome

At the live shell, uppercase `Mount;` was staged and confirmed by the highlighted autocomplete match in `mount-completion-clean.png`. Mount Drives assigned C to the helper disk. The sole partition (partition 1) and ATARep device 1 (primary IDE unit 0; QEMU helper disk) were selected. The table showed `C FAT32` and `U ISO9660 ATAPI`. The drive table is captured in `after-mount-current.png` and HMP output.

The builder stored the unchanged pinned source payload under the valid 8.3 name `FILESYSI.HC`; `include-command-typed.png` records `#include "C:/FILESYSI.HC"`. The include failed with `ERROR: Expecting type at "CISO1Date"`, followed by the compiler exception trace; see `include-result.png` and `include-result-zoom.png`. The helper was not successfully compiled into the session, so no `ISO1FileRead` call was made. `HELLO.HC` was neither included nor compiled nor executed. No U: `FileRead`, `FileFind`, or `Dir` was used.

QEMU was closed with HMP `quit`; PID 38624 was absent on follow-up, and all recorded QEMU PIDs are absent (`qemu-process-status.txt`). Hashes before/after are in `hashes-before-qemu.txt` and `hashes-after-attempt3.txt`. The original ISO, Joliet ISO, helper raw backing image, pinned source, and HELLO.HC are unchanged.

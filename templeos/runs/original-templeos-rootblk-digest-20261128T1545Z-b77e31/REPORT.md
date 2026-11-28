# Original TempleOS root block digest diagnostic

**Outcome: setup-stage failure. No helper preflight, RunFile, or BlkRead occurred.** QEMU 11.1.3 booted original TempleOS V5.03 under TCG with `-net none`. The TempleOS boot ISO and Joliet test ISO were explicitly read-only. Only a fresh QCOW2 overlay backed by the verified FAT32 helper image was writable. No guest formatting, partitioning, or file writes were issued.

## Guest setup and stop point

The helper disk mounted as C:. `Mount` was then used to request U:. ATARep showed device 3 as the ATAPI secondary IDE device with Base0 `0x0170`, Base1 `0x0374`, Unit 1. After selecting `p` and entering `3`, the guest screen showed `I/O Port Base0:` rather than a confirmed return to the drive-letter prompt or a Defined Drives entry for U. The exact state is captured in `evidence/u-device3-staged.png`; preceding captures are `evidence/u-probe-results.png` and `evidence/mount-u-interaction.png`. The mapping was not confirmed, so no helper command was submitted.

## Host-only expected values

The host parser verified the Joliet ISO's root extent is 24 (2048-byte sectors), and the `HELLO.HC;1` root record is at offset 68 with extent 25 and size 25. The host root block `[24*2048:25*2048]` has SHA-256 `86893401FEFBD4C043869905EE004112E06C02485C8CB423880E57DCAE7B8699` and FNV-1a64 `B82532294E6D8BDA`. These are host-side expectations only. There is no guest digest or payload-read evidence.

## Integrity and shutdown

QEMU PID 29108 received HMP `quit` and is absent. Before/after SHA-256 and sizes match for the TempleOS ISO, Joliet ISO, FAT32 raw backing image, helper source, and QCOW2 overlay; see `evidence/input-hashes-before-qemu.json` and `evidence/input-hashes-after-qemu.json`. The first HMP quit attempt left QEMU running; a direct monitor `quit` then exited it. No claim of guest data arrival is supported by this run.


This setup failure was followed by the separately authorized corrected run. The corrected run is documented in the distinct `templeos/runs/original-templeos-rootblk-digest-retry-20261128T152535Z-6bd91a/REPORT.md`; it visibly confirmed U and matched the host root-block FNV. This VM was not resumed.


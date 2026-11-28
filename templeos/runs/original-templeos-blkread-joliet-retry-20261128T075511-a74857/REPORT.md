Fresh-run result: INCONCLUSIVE NEGATIVE. Correct include command returned without a visible error, but the one `IsoProbe;` call produced `ERROR: Undefined identifier at "IsoProbe"`. No `BlkRead` call or guest payload readback occurred. No retry was made.

Run location and prior run
- Fresh folder: `D:\TERI\templeos\runs\original-templeos-blkread-joliet-retry-20261128T075511-a74857`.
- The prior failed run was preserved unchanged at `D:\TERI\templeos\runs\original-templeos-blkread-joliet-probe-20261128T074146-e70db2`.
- The new run used the same validated helper FAT32 raw backing image from that prior run, unchanged, behind a newly created QCOW2 overlay. It reused the same Joliet ISO content in a fresh copy.

Inputs and host-confirmed expected result
- Original TempleOS 5.03 ISO: `D:\TERI\templeos\iso\TempleOS_v5-03.ISO`, 17,346,560 bytes, SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Joliet ISO: `teri-imapi-joliet.iso`, 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- Shared raw helper backing: `D:\TERI\templeos\runs\original-templeos-blkread-joliet-probe-20261128T074146-e70db2\helper-fat32.raw`, 67,108,864 bytes, SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.
- Helper source copy `ISOPROBE.HC`, 1,524 bytes, SHA-256 `17AD6F40ADA591E84D76CEB71B00549521A8B94FA9BBBDFB4694C1D9080BE7A2`.
- Host parse evidence is copied to `evidence/host-joliet-parse.json` and `.txt`: Joliet SVD sector 17, root extent 24 (2048-byte blocks), root size 122; root entry at offset 68 encodes `HELLO.HC;1` in Joliet UCS-2BE, extent 25, size 25. Payload exactly `Print("Hello, World!");\r\n`, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`, host FNV-1a64 `30222AA5770EABEE`.

QEMU launch
- QEMU 11.1.3, TCG, 768 MiB, one CPU, `-net none`.
- The original TempleOS ISO and Joliet ISO each had `readonly=on`. The helper raw base was attached only as a QCOW2 backing file through fresh `helper-fat32-overlay.qcow2`; global `-snapshot` was omitted due the previously observed QEMU read-only raw block-node startup failure. No guest partition/format command was issued, and HELLO.HC was not compiled or executed.
- `qemu-img create -f qcow2 -F raw -b <prior-run>\helper-fat32.raw <this-run>\helper-fat32-overlay.qcow2 64M`.
- Full QEMU command: `evidence/qemu-command.txt`.

Observed guest sequence
1. Declined hard-drive install and tour with `n`.
2. Typed uppercase `Mount;`; `evidence/mount-staged.png` shows Mount autocomplete. Selected C, partition 1, pressed p, selected device 1 (ATA primary IDE master). The drive table showed `C FAT32` (`evidence/c-fat32-mounted.png`).
3. Selected U, pressed p, selected device 3 (ATAPI secondary IDE unit 1). The drive table showed `U ISO9660 ATAPI` (`evidence/u-iso9660-mounted.png`). Returned to `T:/Home>` (`evidence/mount-returned.png`).
4. Typed exactly `#include "C:/ISOPROBE.HC"`, with no trailing character; screen staged it (`evidence/include-staged.png`). Submitted only Return. It returned to `T:/Home>` without a visible include/compiler error (`evidence/include-result.png`).
5. Staged `IsoProbe;` and captured it (`evidence/probe-staged-zoom.png`), then submitted Return once. TempleOS displayed `ERROR: Undefined identifier at "IsoProbe"` and a compiler exception stack (`evidence/probe-result.png` and `evidence/probe-result-zoom.png`). No second invocation followed.
6. QEMU HMP `quit`; PID 27880 is absent (`evidence/shutdown-status.txt`).

Hash verification and evidence
- `evidence/input-hashes-before.txt` and `evidence/input-hashes-after.txt` show unchanged SHA-256 values for the TempleOS ISO, Joliet ISO, shared FAT32 raw backing, and helper source.
- `evidence/qcow2-info-before.txt` and `.txt` after shutdown record fresh overlay details; the overlay remained backed by the raw base.
- `evidence/guest-sequence.txt` records key steps. `evidence/screenshot-hashes.txt` records PNG checksums. Tool scripts in `tools/` record monitor capture and individual key staging.

Interpretation
- Host parsing and guest mounting of the Joliet CD were confirmed.
- This retry confirms that a clean include command did not make `IsoProbe` callable in this session. The failure remains before the raw read, so the probe does not demonstrate that `BlkRead` can read Joliet data, that a custom parser works, or that guest bytes match the host.
- This is not evidence of stock TempleOS ISO9660/Joliet file access. The only content verification remains host-side.


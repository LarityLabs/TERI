Final bounded run result: INCONCLUSIVE NEGATIVE. The semicolon-terminated include line was entered exactly and returned to `T:/Home>` without a visible include/compiler error. The single `IsoProbe;` invocation returned a TempleOS compiler error, `ERROR: Undefined identifier` (displayed at the `;` after the attempted `IsoProbe` identifier) and an exception stack. No `BlkRead` call or guest file payload readback occurred. No retry was made.

Run and preservation
- Fresh run: `D:\TERI\templeos\runs\original-templeos-blkread-joliet-final-20261128T080420-cfb29d`.
- Both previous raw-block runs were left unchanged.
- Reused the previously validated FAT32 raw backing image unchanged behind a newly created QCOW2 overlay. The helper source and Joliet ISO were copied into this run folder.

Guest and host setup
- Original guest: TempleOS 5.03 boot ISO, QEMU 11.1.3, TCG, 768 MiB, one CPU, `-net none`.
- Original TempleOS ISO and Joliet CD were attached explicitly `readonly=on`. Helper FAT32 base was attached through `helper-fat32-overlay.qcow2`; no global `-snapshot` was used, consistent with the earlier observed QEMU read-only raw block-node startup failure.
- No partition/format command was issued. `HelloWorld.HC` was not compiled or executed.
- The input Joliet ISO is 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- Shared raw helper FAT32 base is 67,108,864 bytes, SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`. It remained unchanged after shutdown.
- `ISOPROBE.HC` is 1,524 bytes, SHA-256 `17AD6F40ADA591E84D76CEB71B00549521A8B94FA9BBBDFB4694C1D9080BE7A2`.
- Full QEMU launch command: `evidence/qemu-command.txt`. `qemu-img` create/info evidence is in `evidence/qcow2-create.log` and `qcow2-info-before.txt`/`qcow2-info-after.txt`.

Host Joliet evidence
- The host parse from the same unchanged Joliet ISO is copied to `evidence/host-joliet-parse.json` and `.txt`.
- It found Joliet SVD sector 17, root extent 24 (2048-byte blocks), root size 122 bytes. Root entry offset 68 encodes `HELLO.HC;1` in Joliet UCS-2BE, extent 25, size 25.
- Host payload: `Print("Hello, World!");\r\n`; SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; FNV-1a64 `30222AA5770EABEE`.

Screen-confirmed guest sequence
1. Declined install and tour with `n`.
2. Typed uppercase `Mount;`; `evidence/mount-staged.png` shows the Mount autocomplete. Selected C, partition 1, probed and selected device 1 (ATA primary IDE master). `evidence/c-fat32-mounted.png` shows `C FAT32`.
3. Selected U, probed and selected device 3 (ATAPI secondary IDE unit 1). `evidence/u-iso9660-mounted.png` shows `U ISO9660 ATAPI`.
4. Mount returned to `T:/Home>` (`evidence/mount-returned.png`). Typed exactly `#include "C:/ISOPROBE.HC";`; the staged screenshot shows the final semicolon with no trailing characters (`evidence/include-staged-zoom.png`). After Return, the shell returned cleanly without visible error (`evidence/include-result.png`).
5. Staged `IsoProbe;` and confirmed the exact line (`evidence/probe-staged-zoom.png`), then submitted once. `evidence/probe-result-zoom.png` shows `ERROR: Undefined identifier` and the TempleOS compiler exception stack. No second call followed.
6. Sent HMP `quit`; PID 24900 is absent. Shutdown details: `evidence/shutdown-status.txt`.

Hashes and limitations
- `evidence/input-hashes-before.txt` and `input-hashes-after.txt` show unchanged SHA-256 values for the original TempleOS ISO, Joliet ISO, raw helper backing, and helper source.
- `evidence/screenshot-hashes.txt` records PNG checksums. `tools/` contains HMP capture and key staging scripts.
- This run confirms the guest mounted the Joliet CD and accepted the corrected include line without a visible error, but it does not establish that the include defined `IsoProbe`; the function invocation failed before `BlkRead`. Therefore the custom raw Joliet parser did not run and guest bytes/hash were not verified.
- This is not evidence of stock TempleOS ISO9660/Joliet filesystem support. Host-side parse/readback is the only verified file-content evidence.

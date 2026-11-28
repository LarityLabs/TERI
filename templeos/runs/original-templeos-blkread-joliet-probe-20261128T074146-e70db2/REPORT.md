Run: original TempleOS V5.03 Joliet raw-block probe
Result: INCONCLUSIVE NEGATIVE at helper include; `IsoProbe` was undefined. No `BlkRead` call ran and no guest content readback was obtained.

Scope and boundaries
- Canonical workspace: D:\TERI. All new files are in this run folder only.
- Guest: original TempleOS V5.03 boot ISO (not Aiwnios), booted under QEMU TCG. Network disabled (`-net none`). No guest partition/format command and no intentional guest writes.
- Original TempleOS ISO and Joliet test ISO were attached with `readonly=on`. Helper FAT32 backing image was protected by a QCOW2 overlay; no global `-snapshot` was used because QEMU rejects read-only raw hard-drive nodes in this environment. The helper raw backing hash remained unchanged.
- This was intended as a transient custom parser test using the stock public `BlkRead` API. It was not a test of stock ISO filesystem support. The HelloWorld source was not compiled or executed.

Host-side Joliet parse
- Input: `teri-imapi-joliet.iso`, 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- `tools/parse_joliet.py` scans volume descriptors from sector 16, finds Joliet SVD at sector 17 (`%/E`), reads root record at offset 156, and parses directory records.
- Root directory record: extent 24 in 2048-byte units; size 122 bytes. Host parser found the `HELLO.HC;1` Joliet UCS-2BE bytes `00480045004C004C004F002E00480043003B0031` in root record offset 68, record length 54, extent 25, file size 25 bytes.
- Payload verified exactly as `Print("Hello, World!");\r\n`; SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; host FNV-1a64 `30222AA5770EABEE`.
- Exact parsed descriptors, record offsets/bytes, payload, and hashes: `evidence/host-joliet-parse.json` and `.txt`.

Transfer probe and host validation
- The 1,524-byte HolyC helper is `source-content/ISOPROBE.HC`, SHA-256 `17AD6F40ADA591E84D76CEB71B00549521A8B94FA9BBBDFB4694C1D9080BE7A2`.
- It was intended to read four 512-byte sectors at `dv->root_clus * dv->spc`, scan 2048-byte Joliet directory records for low-byte `HELLO.HC;`, then read the file extent and print bytes/FNV-1a64. It contains no write calls. The host parse enforced exact version suffix `;1`; the helper's name match checked `HELLO.HC` and `;` but did not additionally check the trailing version digit.
- FAT32 builder command: `py -3 tools/build_fat32.py`. Independent validation command: `py -3 tools/validate_fat32_independent.py`.
- Helper image: 67,108,864 bytes (64 MiB), FAT32 partition start LBA 2048, 129,024 sectors, 127,006 data clusters. Validation confirmed file alias `ISOPROBE.HC`, 1,524 bytes, SHA-256 above, FAT copies equal, and exact payload match. Raw image SHA-256 `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.
- QCOW2 overlay: `helper-fat32-overlay.qcow2`, 64 MiB virtual size, 192 KiB file, backed by `helper-fat32.raw`; before/after details are in `evidence/qcow2-info-before.txt` and `evidence/qcow2-info-after.txt`.

Pinned source provenance
- Commit: `c26482bb6ad3f80106d28504ec5db3c6a360732c` of `https://github.com/cia-foundation/TempleOS`.
- `Kernel/BlkDev/DskBlk.HC`, URL `https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskBlk.HC`, SHA-256 `3D6BAE5B82B5FD8A7CDA611AAA8FE024182E5BC1E924D0A6D8630C612108B87A`. The pinned function signature is `Bool BlkRead(CDrv *dv,U8 *buf,I64 blk,I64 cnt)`; BDT_ATAPI dispatches to `ATARBlks`.
- `Kernel/BlkDev/DskCDDVD.HC`, URL `https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskCDDVD.HC`, SHA-256 recorded in `evidence/artifact-hashes.txt`.
- `Adam/ABlkDev/Mount.HC`, URL `https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC`, SHA-256 recorded in `evidence/artifact-hashes.txt`.

Guest steps and observed outcome
1. Booted with hard-drive install declined (`n`) and tour declined (`n`).
2. At `T:/Home>`, typed uppercase `Mount;`; screenshot `evidence/mount-staged.png` shows uppercase `M` and Mount autocomplete. Submitted it.
3. Selected C, partition 1, ATA device 1 (primary IDE master). Mount drive table visibly reported `C FAT32`, screenshot `evidence/helper-selected-zoom2.png`.
4. Selected U, pressed `p`, selected device 3 (ATAPI secondary IDE unit 1, the added Joliet CD). Mount drive table visibly reported `U ISO9660 ATAPI`, screenshot `evidence/joliet-selected.png`.
5. The include input was staged and submitted as shown in `evidence/include-result-zoom.png`: it visibly contains a stray trailing `C` after the closing quote (`#include "C:/ISOPROBE.HC"C`). A single `IsoProbe;` invocation produced TempleOS `ERROR: Undefined identifier at "IsoProbe"` and compiler exception stack in `evidence/probe-result-zoom.png`. It was not retried. No raw-block read was executed.
6. QEMU was exited through HMP `quit`. PID 3544 is absent. Exact QEMU invocation is in `evidence/qemu-command.txt`; QEMU version is `11.1.3`.

Hashes and evidence
- Original TempleOS ISO SHA-256 before and after: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Joliet ISO before and after: `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- FAT32 raw backing image before and after: `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`.
- Input hashes: `evidence/input-hashes-before.txt`, `evidence/input-hashes-after.txt`; artifacts/source/screenshot hashes: `evidence/artifact-hashes.txt`.
- QEMU screenshots in `evidence/` preserve the mount and compile-error screens. HMP monitor transcripts/capture scripts are in `tools/` and `evidence/`.

Limitations
- The guest error occurred before helper invocation, so this run does not establish that the custom Joliet parser compiles, that `BlkRead` successfully reads the Joliet CD, or that guest bytes/hash match the host.
- This does not establish native TempleOS ISO9660/Joliet file access. The only successful data verification was the host-side parse/readback.

- Interactive key sequence is recorded in `evidence/guest-sequence.txt`. Screenshot SHA-256s are in `evidence/screenshot-hashes.txt`. HMP capture and key-control scripts are in `tools/`.

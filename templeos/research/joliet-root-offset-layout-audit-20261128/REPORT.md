# Joliet root offset layout audit

**Date:** 2026-11-28  
**Scope:** read-only comparison of the pinned TempleOS V5.03 `CISOPriDesc` structure, the preserved Joliet SVD bytes, and the latest guest metadata output. No VM was launched and no media or prior run evidence was changed.

## Finding

The pinned structure places `CISOPriDesc.root_dir_record` at byte offset 152: the fields before it total 80 + 8 + 32 + 4 + 4 + 4 + 20 bytes. `CISODirEntry.loc` begins two bytes into that record, at descriptor offset 154. The ISO9660 volume-descriptor root record begins at offset 156, and its extent field begins at offset 158. This is a four-byte layout mismatch.

The preserved Joliet supplementary descriptor at sector 17 has bytes `22 00 18 00 00 00` beginning at byte 156. The host-parsed extent is 24 (`0x18`) and size is 122 bytes. The pinned kernel layout instead reads its location from bytes 154–157, `00 00 22 00`, which is little-endian `0x00220000`. The latest original-TempleOS run printed `fs=3 root=220000 spc=4`; that observed value exactly matches the misaligned field calculation. This is strong evidence that the pinned `CISOPriDesc` padding explains the bad root extent.

In the pinned header, `pad[20]` follows `log_block_size`; a 24-byte pad would align `root_dir_record` at offset 156 for the ISO descriptor layout. This identifies a source-level structure-offset defect in the pinned source path; it does not establish what upstream intended or that any guest root read succeeded.

## Evidence

- Source: pinned commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`, `Kernel/KernelA.HH` lines 2468–2488 and `Kernel/BlkDev/DskCDDVD.HC` lines 1–62. `ISOInit` assigns `dv->root_clus=de->loc.little` from that structure.
- Image: `templeos/runs/original-templeos-rootinit-probe-retry-20261128T1430Z-7a93c1/teri-imapi-joliet.iso`, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`; machine-readable byte offsets are in `descriptor-offset-evidence.json`.
- Guest result: `templeos/runs/original-templeos-rootinit-probe-retry-20261128T1430Z-7a93c1/REPORT.md` records `ISO_META fs=3 root=220000 spc=4`, with the guard stopping before `BlkRead`.

## Bounded next diagnostic

The host image parser has already validated root extent 24 and 2,048-byte logical blocks, corresponding to 512-byte block 96 and four blocks. In one fresh read-only-media VM, call `DskCacheInvalidate(Let2Drv('U'))`, require `spc=4`, and use that host-verified extent (24) directly for a single 4-block `BlkRead` at offset 96. Search only the returned 2,048-byte root block for `HELLO.HC;1` and its record extent/size; do not read the payload. Stop on any error or mismatch. This would test raw ATAPI block reading using validated host coordinates; it would bypass the pinned kernel's misaligned `root_clus` and would not establish stock ISO/Joliet filesystem support.

# ATAPI/Joliet probe initialization audit

**Scope:** read-only source/evidence diagnosis of run `D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2`. No guest was launched and no existing run evidence or hash files were changed.

## Finding

The capture supports an initialization-order bug in `ISOPROBE.HC`, not a wrong U: drive selection. The helper obtains the intended mounted U `CDrv`, but prints and uses `root_clus`/`spc` before the removable ATAPI device has been initialized. `Mount` registers the ATAPI device as `FSt_ISO9660` with size zero; that add path does not call `ISOInit`. The drive slot was zeroed, so before initialization its `root_clus` and `spc` are both zero. The probe then freezes `blk=0`. Its first `BlkRead` is the operation that triggers `BlkDevInit`, which in turn runs cache invalidation and `ISOInit`; that is too late to change the already computed local `blk`.

The observed `ISO_PROBE_FILE_NOT_FOUND` is therefore consistent with scanning bytes from block zero instead of the Joliet root directory. It does **not** establish that the root directory or target payload was read. The probe never prints the metadata again after `BlkRead`, so this evidence cannot tell us whether the deferred `ISOInit` ultimately populated U with the expected root values. Also, `BlkRead` initializes its return value to `TRUE` and its catch path does not change it, so the lack of `ISO_PROBE_ROOT_READ_FAIL` alone is not proof that the physical read completed successfully.

**Confidence:** high that the printed zeros were read before lazy initialization, and high that the helper computed the wrong block address. Whether `ISOInit` completed successfully during that first read is unobserved.

## Correct device, stale metadata

The guest capture `evidence/joliet-device-entered.png` shows U mapped as `ISO9660 ATAPI`, Base0 `0x170`, Base1 `0x374`, Unit `1`; the preceding ATARep list identifies that as detected device 3. `evidence/hmp-info-block.txt` maps the supplied TempleOS ISO to `ide1-cd0` (read-only) and the added Joliet ISO to `ide1-cd1` (read-only). The Mount result also keeps the boot CD at T and maps the added CD at U. Thus `Let2Drv('U')` points at the intended Joliet drive structure in this run.

The host parser for the unchanged Joliet image found the SVD at sector 17 and root extent 24 (2048-byte sectors), root directory size 122 bytes, with `HELLO.HC;1` at root-record offset 68 and file extent 25/size 25. After ISO initialization, the expected driver values are `root_clus=24`, `spc=4` (512-byte sectors per 2048-byte ISO block), so the root read starts at 96 512-byte sectors and reads 4 sectors. The probe prints `root=0 spc=0` before its first `BlkRead`, calculates block zero, and never recomputes that offset after initialization.

## Pinned-source path

All references below point to TempleOS commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`; the local checkout at `D:\TERI\templeos\research\interactive-compiler-include-audit-20261128T081617-1572df\source` is detached at that commit and clean.

- [`DrvMakeFreeSlot` zeroes the CDrv slot](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskDrv.HC#L38-L48); [`CDrv` places `root_clus` and `spc` in that structure](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KernelA.HH#L2688-L2703).
- [`Mount` selects T–Z for ATAPI and executes `BlkDevAdd`](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC#L16-L24), [without a follow-up init in the non-whole-drive path](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC#L116-L127). The [ATAPI branch only marks the drive ISO9660 and size zero](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskAddDev.HC#L155-L167); `BlkDevLockFwdingSet` only selects a shared controller lock ([DskAddDev.HC L1-L25](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskAddDev.HC#L1-L25)).
- The drive-letter lookup [returns the mapped `CDrv`](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskDrv.HC#L188-L203). The probe’s `Let2Drv('U')` therefore selects the already mapped U slot; it does not initialize it.
- On first use, [`BlkDevInit` initializes ATAPI and calls `DskCacheInvalidate`](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskBlkDev.HC#L93-L108). `DskCacheInvalidate` calls [`ISOInit` for ATAPI media unless read-only override is set](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskDrv.HC#L218-L235). The `BlkRead` path invokes `BlkDevInit` internally ([DskBlk.HC L31-L69](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskBlk.HC#L31-L69)).
- [`ISOInit` sets `spc`, clears `root_clus`, scans descriptors, and assigns root extent from a supplementary descriptor](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskCDDVD.HC#L1-L62). On its caught-error path it preserves `spc` but resets root to zero, so `root=0, spc=0` at the probe’s initial print is evidence that the field read preceded `ISOInit`, not that an already completed `ISOInit` failed.
- `DskCacheInvalidate` is declared public for callers in [KernelC.HH L391](https://github.com/cia-foundation/TempleOS/blob/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/KernelC.HH#L391).

## One bounded next check

If this route is continued in a separately authorized fresh VM, force and verify initialization before deriving a block address. Use the public removable-media refresh path once, then inspect metadata and—only if it matches the host parse—read exactly the single 2048-byte Joliet root block:

```holyc
CDrv *dv=Let2Drv('U');
DskCacheInvalidate(dv);
Print("U fs=%X root=%X spc=%X\n",dv->fs_type,dv->root_clus,dv->spc);
```

Require `root_clus=24` and `spc=4` before computing `blk=96` and making one `BlkRead` of 4 sectors. Stop on any other values or read error; do not read the HELLO extent in this metadata/root-block check. `DskCacheInvalidate` is the source-declared public path for removable-media refresh and leads to ISOInit; this proposal is not evidence that the check has been run.

## Preserved run evidence and hashes

The prior run remains unchanged. Inspect [`REPORT.md`](D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2\REPORT.md), [`ISOPROBE.HC`](D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2\ISOPROBE.HC), [`joliet-device-entered.png`](D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2\evidence\joliet-device-entered.png), [`mount-returned.png`](D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2\evidence\mount-returned.png), [`runfile-result-zoom.png`](D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2\evidence\runfile-result-zoom.png), host parse files, and before/after hash manifests.

Post-run hashes (matching the recorded pre-run values):

- TempleOS ISO, 17,346,560 bytes: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`
- Joliet ISO, 53,248 bytes: `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`
- Shared FAT32 raw helper base, 67,108,864 bytes: `7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695`
- `ISOPROBE.HC`, 1,524 bytes: `17AD6F40ADA591E84D76CEB71B00549521A8B94FA9BBBDFB4694C1D9080BE7A2`

No guest or image was modified during this audit.

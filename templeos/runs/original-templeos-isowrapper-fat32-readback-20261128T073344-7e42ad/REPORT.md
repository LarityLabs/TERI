# Wrapper declaration source audit

- Run: original TempleOS transient helper follow-up, no QEMU run performed.
- Pinned commit: `c26482bb6ad3f80106d28504ec5db3c6a360732c`.
- `KernelA.HH` was fetched from the pinned raw URL and is 92,628 bytes, SHA-256 `1B4B6D8B6AEEAEDFD2B11536B84557D9D2EFC05FF38200020CD7A4A94DCD7D41`.
- The unchanged helper `FileSysISO.HC` was copied from the previous pinned-source run; SHA-256 `B3BBC53EDAB277F779769A051BCA12439E7E7080D5915FA05551436DE666853E`.

## Finding

The requested exact declarations are not present in the pinned `Kernel/KernelA.HH`. It defines `CPalindromeU16` and `CPalindromeU32` at lines 2423–2431. Full-file searches for `CISO1Date`, `CISO1DirEntry`, and `ISO1_BASE_YEAR` return no matches. The fetched pinned `KernelB.HH` and `KernelC.HH` also return no matches. Search outputs are preserved in `source-type-search.txt`.

The pinned `Kernel/BlkDev/FileSysISO.HC` uses `CISO1Date` in its first declaration and uses `CISO1DirEntry` throughout, but does not define either. The pinned `Kernel/BlkDev/DskCDDVD.HC` defines/use `CISODirEntry` and `CISOPriDesc` (different names) and does not provide the ISO1 types. The pinned `Adam/Opt/Boot/DskISO9660.HC` also uses `CISO1DirEntry` without defining it. Source URLs for the latter two inspection points are preserved below.

- https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskCDDVD.HC
- https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/Opt/Boot/DskISO9660.HC

## Scope and result

No wrapper was written because the exact pinned declarations needed to make it compile were not found; inventing type layouts would not meet the source-guided requirement. No FAT image was built, no QEMU process was launched, no guest command was sent, and no guest media was accessed or changed. The new run folder preserves the fetched source and audit artifacts. This is a source-provenance blocker, not a TempleOS guest test result.

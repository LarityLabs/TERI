# TempleOS Joliet direct ISO1FileRead retry

- Date: 2026-11-28 (America/New_York).
- Guest: original TempleOS 5.03 from the supplied TempleOS ISO; this is not Aiwnios.
- QEMU: 11.1.3, machine `pc`, 768 MiB, one vCPU, TCG, `-snapshot`, `-net none`. Both CDs were attached with `readonly=on`; `hmp-info-block.txt` confirms IDE secondary master/slave and read-only status.
- Result: `Mount;` succeeded when entered with uppercase `M`; the guest showed `U ISO9660 ATAPI`. The direct `ISO1FileRead(...)` expression was rejected by the HolyC parser before execution: `ERROR: Invalid val at "ISO1FileRead"` and `ERROR: Compiler Parse Error at "ISO1FileRead"`. The file was not read. No guest source was compiled or executed.
- QEMU shutdown: HMP `quit`; QEMU PID 30120 was absent on follow-up.

## Inputs

- Original ISO: `D:\TERI\templeos\iso\TempleOS_v5-03.ISO`, SHA-256 before and after `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Secondary image: `teri-imapi-joliet.iso`, 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- Source: `HELLO.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; exact bytes decode to `Print("Hello, World!");` plus CRLF.
- Host expected FNV-1a 64-bit checksum: `30222AA5770EABEE`. This was not produced by the guest because the call did not execute.

## Procedure and evidence

The Joliet image and `HELLO.HC` were copied unchanged from the earlier IMAPI2FS Joliet run. `command.txt` preserves the exact QEMU launch command. The guest declined the install and tour prompts, then at `T:/Home>` received `Mount;`: uppercase `M` was sent explicitly using HMP `sendkey shift-m`. The pre-submit autocomplete screenshot `mount-completion.png` shows the `Mount` match highlighted. After submission, the guest displayed Mount Drives, assigned `U`, probed ATAPI, and listed device 2 as secondary IDE ATAPI unit 1. After selecting device 2, the defined-drive table showed `U ISO9660 ATAPI`.

The exact staged guest expression is in `guest-readback-command.txt`; key mapping is preserved in `typed-readback-keymap.txt`. The guest's visible parser output is preserved in `readback-error.png` and `readback-error-zoom.png`. `hmp-info-block.txt` preserves device mappings, `qemu-guest.log` and `qemu-version.txt` are included, and `shutdown-and-hashes.txt` records shutdown and hash results.

The requested read expression was:

```holyc
I64 size,attr,i; U64 h; U8 *b; b=ISO1FileRead(Let2Drv('U'),"/","HELLO.HC",&size,&attr); if(b){h=0xCBF29CE484222325;for(i=0;i<size;i++)h=(h^b[i])*0x100000001B3;Print("SIZE=%d ATTR=%X FNV1A64=%X TEXT=[%s]",size,attr,h,b);Free(b);}else Print("READ=NULL SIZE=%d ATTR=%X",size,attr);
```

The pinned source for this entry point is `Kernel/BlkDev/FileSysISO.HC` at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c` (https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/FileSysISO.HC). Separate inspection of pinned `Kernel/Kernel.PRJ` and `Kernel/BlkDev/MakeBlkDev.HC` shows the kernel project includes `MakeBlkDev`, whose include list contains the RedSea and FAT implementations and `DskCDDVD` but omits `FileSysISO.HC`. This makes the missing runtime symbol a plausible source-level explanation for `Invalid val`; this run did not test source loading or establish guest file readability.

## Relation to prior failed run

The prior run `original-templeos-iso1file-readback-20261128T064208-e18b44` is preserved separately. It typed lowercase `mount;` and stopped at `Undefined identifier at ";"`. This retry explicitly used uppercase `Mount;` and proved that the mount menu opens; it then stopped at the `ISO1FileRead` parser error. Neither run read the file in the guest. A bounded follow-up is checking whether `FileSysISO.HC` is present on the read-only T: boot CD and, if so, whether dynamically including it into the current HolyC session exposes the helper. No guest source execution or media write is in scope.

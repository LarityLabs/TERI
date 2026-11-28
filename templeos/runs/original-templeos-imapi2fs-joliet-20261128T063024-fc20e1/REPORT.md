# IMAPI2FS ISO9660 + Joliet ATAPI diagnostic

- Date: 2026-11-28 (America/New_York)
- Guest: original TempleOS 5.03 booted from the supplied ISO; this is not Aiwnios.
- QEMU: 11.1.3, machine `pc`, TCG, 768 MiB RAM, one vCPU, `-snapshot`, `-net none`.
- Original TempleOS ISO SHA-256 before and after: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Source: `source-content/HELLO.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; contents are `Print("Hello, World!");` plus CRLF.
- IMAPI2FS image: `teri-imapi-joliet.iso`, 53,248 bytes (26 × 2,048-byte blocks), SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.

## Image build and Windows validation

`build_and_validate_imapi2fs_joliet.ps1` is a reusable Windows PowerShell builder using `IMAPI2FS.MsftFileSystemImage`. It sets `FileSystemsToCreate=3` (ISO9660 plus Joliet), Level 1, volume name `TERI_HELLO`, session start block zero, and adds only `HELLO.HC` with `Root.AddTree`. The result stream is saved using `SHCreateStreamOnFileEx` and `IStream.CopyTo`. The exact invocation is in `builder-command.txt`.

The script scanned the volume descriptors and recorded types `1,2,255`; the supplementary descriptor escape bytes are `%/E`. Windows mounted the image read-only as CDFS at `E:`, listed `HELLO.HC` at 25 bytes, read it, and matched its bytes to the host source (`payload_bytes_match=True`). It then dismounted the image (`Attached=False`). The full transcript is `imapi-build-and-validation.log`.

The previous ISO9660-only run failed at `ISOInit`. The pinned [DskCDDVD.HC ISOInit implementation](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskCDDVD.HC) ignores primary descriptors (type 1), initializes `root_clus` on a supplementary descriptor (type 2), and throws at the terminator if type 2 has not appeared (source lines 13–39). This run supplies the supplementary descriptor that the driver requires.

## QEMU and TempleOS result

The original ISO was attached read-only at IDE secondary master (`ide1-cd0`) and the IMAPI image read-only at secondary slave (`ide1-cd1`). `hmp-blocks.txt` preserves the QEMU `info block` mapping and read-only state. Both CD images were used with `-snapshot`; network was disabled.

Using pinned [Mount.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC), I left the boot CD as `T`, mounted the secondary ATAPI device as `U`, and selected ATARep device 2 (secondary IDE unit 1). The drive table displayed `U ISO9660 ATAPI`.

`Dir("U:/");` did not list `HELLO.HC`. The visible output was:

```text
&Drv &DskChg &Drv &DirContextNew ERROR: File System Not Supported
&Drv &DirContextNew &FilesFind &Dir ERROR: File System Not Supported
No matching entries
```

The screen is preserved in `dir-result.png`; `dir-result-zoom.png` enlarges the output. No guest file listing or byte read was demonstrated. No include, compile, or execution command was sent. The cause of the later `File System Not Supported` output is not established by this run.

## Shutdown and evidence

QEMU received HMP `quit`; `shutdown-and-hashes.txt` records that the monitor stopped listening and the process exited. It also records the source, custom ISO, and unchanged original ISO hashes. No disk formatting or guest writes were performed.

The folder contains the reusable builder, Windows validation transcript, exact QEMU and builder commands, hashes, guest key sequence, QEMU and guest logs, screenshots, and raw PPM captures. Main screenshots: `boot2.png`, `install-no.png`, `tour-prompt.png`, `mount-letter.png`, `mount-u.png`, `atarep.png`, `device-selected.png`, `mounted-shell.png`, `dir-typed.png`, `dir-result.png`, and `dir-result-zoom.png`.

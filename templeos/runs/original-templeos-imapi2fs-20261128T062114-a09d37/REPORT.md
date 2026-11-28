# IMAPI2FS ISO9660 ATAPI transfer diagnostic

- Date: 2026-11-28 (America/New_York)
- Guest: original TempleOS 5.03 from the supplied ISO; distinct from Aiwnios.
- QEMU: 11.1.3, machine `pc`, TCG, 768 MiB RAM, one vCPU, `-snapshot`, `-net none`.
- Original ISO SHA-256 before/after: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Source: `source-content/HELLO.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; content `Print("Hello, World!");` plus CRLF.
- Windows IMAPI2FS image: `teri-imapi.iso`, 45,056 bytes (22 × 2,048-byte blocks), SHA-256 `3046E85F851BCD80E7FCB4CB492A449C8643C3ED921614F43B3F2127DECD34EE`.

## Builder and host validation

`build_and_validate_imapi2fs.ps1` is the reusable builder/verification script. It creates `IMAPI2FS.MsftFileSystemImage`, selects ISO9660 only (`FileSystemsToCreate=1`), Level 1, volume name `TERI_HELLO`, session start block zero, adds only `HELLO.HC` using `Root.AddTree`, calls `CreateResultImage`, and writes the COM `IStream` to the ISO with `SHCreateStreamOnFileEx`/`IStream.CopyTo`.

The script mounted the output on Windows with `Mount-DiskImage -Access ReadOnly`. Windows exposed volume `E:` as CDFS and listed `HELLO.HC` at 25 bytes. It read the mounted bytes and compared them byte-for-byte to the source (`payload_bytes_match=True`), then dismounted the image (`Attached=False`). Full output is in `imapi-build-and-validation.log`.

Microsoft references: [IFileSystemImage](https://learn.microsoft.com/en-us/windows/desktop/api/imapi2fs/nn-imapi2fs-ifilesystemimage), [CreateResultImage](https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/nf-imapi2fs-ifilesystemimage-createresultimage) (documents saving a single-session, start-block-zero result as an ISO), [SHCreateStreamOnFileEx](https://learn.microsoft.com/en-us/windows/desktop/api/shlwapi/nf-shlwapi-shcreatestreamonfileex).

Exact builder invocation is in `builder-command.txt`.

## TempleOS result

The original ISO was attached read-only as `ide1-cd0`; the IMAPI ISO was attached read-only as `ide1-cd1`. QEMU `info block` output in `hmp-blocks.txt` confirms both paths and read-only state. The pinned [TempleOS V5.03 Mount.HC](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC) assigns T–Z to ATAPI. With the guest boot CD left at `T`, I used `Mount;`, selected `U`, probed devices, and selected dev 2 (secondary IDE ATAPI unit 1, matching `ide1-cd1`). The drive table displayed `U ISO9660 ATAPI`.

A read-only `Dir("U:/");` did **not** list a file. The guest raised:

```text
Except:Drv:ISOInit+0x027A;
&DskCacheInvalidate+0x0007;
&BlkDevInit+0x0496;
&DskChg+0x002D;
```

The exact full-screen capture is `dir-result.png`; `dir-result-zoom.png` enlarges the exception text. The guest did not verify file presence/readability, so no guest file open, include, compile, or execution was attempted. Windows-side ISO validity and byte equality are established independently. The pinned [DskCDDVD.HC ISOInit implementation](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/DskCDDVD.HC) clarifies this specific failure: it ignores primary descriptors (type 1), sets `root_clus` only when it reaches a supplementary descriptor (type 2), and throws `Drv` if it reaches the terminator first (lines 13–39). The IMAPI image in this run was configured ISO9660 only, so the exception is consistent with the absence of a Joliet supplementary descriptor. A separate run is testing that condition with ISO9660 plus Joliet.

## Shutdown and preserved evidence

QEMU received HMP `quit`; `shutdown-and-hashes.txt` records that the monitor port stopped listening and the process exited, along with final hashes. The original TempleOS ISO hash remained unchanged. No guest files, baseline data, shared docs, or production sources were modified.

Artifacts include `command.txt`, `builder-command.txt`, `build_and_validate_imapi2fs.ps1`, `imapi-build-and-validation.log`, `source-content/HELLO.HC`, `teri-imapi.iso`, `qemu-version.txt`, `hmp-blocks.txt`, `qemu-guest.log`, `guest-steps.txt`, `shutdown-and-hashes.txt`, PPM captures, and PNG screenshots. Main screenshots: `boot2.png`, `install-no.png`, `tour-prompt.png`, `mount-letter.png`, `mount-u.png`, `atarep.png`, `device-selected.png`, `mounted-shell.png`, `dir-typed.png`, `dir-result.png`, `dir-result-zoom.png`.

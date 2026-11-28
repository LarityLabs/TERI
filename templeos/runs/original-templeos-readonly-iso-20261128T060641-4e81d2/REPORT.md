# Original TempleOS read-only source transfer attempt

- Date: 2026-11-28 (America/New_York)
- Guest: original TempleOS 5.03, booted from the supplied ISO; this is not Aiwnios.
- QEMU: 11.1.3, `pc`, TCG, 768 MiB RAM, one vCPU, `-snapshot`, `-net none`.
- Original ISO SHA-256 before and after: `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Host source: `HelloWorld.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`. Contents are `Print("Hello, World!");` followed by CRLF.
- Transfer image: `teri-hello.iso`, 45,056 bytes, SHA-256 `336485F73A56431D6FBAFD2D12AC13CE20C3F3116F2F0186D5CA7E3DA25CFE79`.

## Image builder and validation

The image was made by the included `build_iso9660.py` using Python 3 standard library only (no COM or external ISO package). It creates a minimal 22-sector ISO9660 image with a Level 1 8.3 directory identifier `HELLO.HC;1`, and checks the primary volume descriptor, directory entry, file extent, size, and payload. The host-side file retains the name `HelloWorld.HC`. The exact builder invocation is recorded in `build-command.txt`:

```powershell
python "D:\TERI\templeos\runs\original-templeos-readonly-iso-20261128T060641-4e81d2\build_iso9660.py" "D:\TERI\templeos\runs\original-templeos-readonly-iso-20261128T060641-4e81d2\HelloWorld.HC" "D:\TERI\templeos\runs\original-templeos-readonly-iso-20261128T060641-4e81d2\teri-hello.iso"
```

An earlier pre-guest image used an overlong Level 2 identifier. After it was flagged, I cleanly closed the initial QEMU boot before any guest keystrokes, changed the builder to `HELLO.HC;1`, regenerated the image, and launched the guest again. Only the corrected Level 1 image was used for the Mount/file-access attempt described below.

## QEMU setup and source basis

The exact QEMU command is in `command.txt`. It attached the original disc at IDE secondary master (`ide1-cd0`) and the new image at secondary slave (`ide1-cd1`), both `readonly=on`. QEMU `info block` output is preserved in `hmp-blocks.txt`; both entries show read-only media and their expected backing paths. The original ISO was not modified.

The pinned V5.03 `Mount.HC` source assigns `T`–`Z` to ATAPI CD/DVD drives, calls `ATARep`, and accepts an enumerated device number. Source: [Mount.HC at pinned commit c26482bb6ad3f80106d28504ec5db3c6a360732c](https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Adam/ABlkDev/Mount.HC).

Guest steps were staged and captured:

1. Declined the install and tour prompts, reaching `T:/Home>`.
2. Entered `Mount;`, chose `U`, and chose `p` at the hardware-probe prompt.
3. ATARep showed device 1 as the original secondary-master boot CD, unit 0, and device 2 as secondary-slave ATAPI, unit 1. QEMU's block map independently tied the added image to `ide1-cd1`.
4. Selected device 2. The Mount drive table then displayed `U ISO9660 ATAPI` while `T` remained the original boot drive. Exited the Mount prompt.
5. Entered `Dir("u:/");` to list the mounted image. TempleOS raised a red exception beginning `Except:Drv:ISOInit...`; the screenshot does not show a file listing. The zoomed capture is `dir-result-zoom.png`.

File presence/readability was therefore **not verified**. No `HELLO.HC` was opened, no include/compile/run command was sent, and no file was written to either guest CD. The source execution gate was not reached. The ISOInit exception cause is unverified; this run does not establish that TempleOS cannot read a correctly made ISO from ATAPI.

## Shutdown and artifacts

QEMU received HMP `quit`; `shutdown-and-hashes.txt` records that port 4450 was no longer listening and the process had exited, plus the final ISO hashes. `qemu-guest.log` is included.

The run folder preserves the builder script, harmless source, custom ISO, exact commands and hashes, HMP transcripts, screenshots, and PPM captures. Key screenshots include `boot2.png`, `mount-letter.png`, `mount-u-selected.png`, `atapi-probe.png`, `atapi-mounted.png`, `mounted-shell.png`, `dir-result.png`, and `dir-result-zoom.png`.

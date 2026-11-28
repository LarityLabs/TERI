# In-memory ISO helper availability check

- Date: 2026-11-28 (America/New_York).
- Guest: original TempleOS 5.03 booted from the supplied TempleOS ISO; not Aiwnios.
- QEMU: 11.1.3, machine `pc`, 768 MiB, one vCPU, TCG, `-snapshot`, `-net none`; original and Joliet CDs attached read-only. `hmp-info-block.txt` confirms both CD block backings are read-only.
- Outcome: `Mount;` opened after explicitly sending uppercase M and accepting the highlighted `Mount` autocomplete match. ATARep showed device 2 as secondary IDE ATAPI unit 1; the drive table showed `U ISO9660 ATAPI`. A generic `FileRead` against T: for `T:/Kernel/BlkDev/FileSysISO.HC` returned `File not found: "T:/Kernel/BlkDev/FileSysISO.HC"`. The attempted conditional then showed `ERROR: Missing expression at "else"` / compiler parse error. The requested helper file was not included, `ISO1FileRead` was not called, and no file on U was read. No source compile or execution was attempted.
- Shutdown: QEMU was closed with HMP `quit`; PID 25020 was absent after shutdown.

## Inputs and hashes

- Original ISO: `D:\TERI\templeos\iso\TempleOS_v5-03.ISO`, SHA-256 before and after `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B`.
- Secondary IMAPI2FS Joliet image: `teri-imapi-joliet.iso`, 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675`.
- Harmless input: `HELLO.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; contents are `Print("Hello, World!");` + CRLF.

## Commands and evidence

`command.txt` preserves the exact QEMU launch command. `Mount;` was typed with uppercase M using HMP `sendkey shift-m`; `mount-completion.png` shows the highlighted `Mount` autocomplete entry. `mount-ready.png` records the staged command. The screenshots and guest screens were captured with QEMU HMP `screendump`; `source-presence-result.png` shows the selected U drive and the failed boot-CD file lookup. The staged and submitted generic file-presence command is in `guest-source-presence-command.txt`; its key map is in `source-presence-keymap.txt`. The exact visible error is also enlarged in `source-presence-result-zoom.png`. `guest-actions.txt`, `hmp-info-block.txt`, `qemu-version.txt`, `qemu-guest.log`, `hashes-before.txt`, `hashes-after.txt`, and `shutdown-qemu.py` preserve the transcript and environment details.

Pinned source evidence supplied for the task: `Kernel/BlkDev/MakeBlkDev.HC` includes `FileSysRedSea`, `FileSysFAT`, and `DskCDDVD`, but not `FileSysISO.HC`; the latter defines `ISO1FileRead` at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`. The generic `FileRead` check did not find the helper on the live boot CD at the requested path, so this run makes no claim about in-memory compilation or guest-side Joliet file reading. No experiment registry change was made.

## Scope boundary

The previous lowercase Mount failure and uppercase Mount/ISO1FileRead parser failure are separate preserved runs. This third run confirms the drive setup and records the helper path as missing on T:. It stopped at that check, without include, a U: `FileRead`/`FileFind`/`Dir`, guest media writes, or compilation/execution of `HELLO.HC`.

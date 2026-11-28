# TempleOS Joliet direct ISO1FileRead diagnostic

- Run: original TempleOS 5.03; not Aiwnios.
- Date: 2026-11-28 (America/New_York).
- Result: stopped at the `Mount;` invocation. No device letter was selected, `ISO1FileRead` was not called, and the source was not read inside the guest. No compile or execution was attempted.
- QEMU: 11.1.3, `pc`, 768 MiB, one vCPU, TCG, `-snapshot`, `-net none`; both CD images attached `readonly=on`. `hmp-info-block.txt` confirms `ide1-cd0` is the original ISO and `ide1-cd1` is the copied Joliet image, both read-only. QEMU exited after HMP `quit`; no QEMU process remained.

## Inputs and hashes

- Original TempleOS ISO: `D:\TERI\templeos\iso\TempleOS_v5-03.ISO`, 17,346,560 bytes, SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` before and after the run.
- Read-only secondary image copied from the prior validated IMAPI2FS run: `teri-imapi-joliet.iso`, 53,248 bytes, SHA-256 `5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675` before and after.
- Harmless source copy: `HELLO.HC`, 25 bytes, SHA-256 `19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796`; contents are `Print("Hello, World!");` plus CRLF. Expected host-side FNV-1a 64-bit checksum: `30222AA5770EABEE` (`expected-readback.txt`). This checksum was not calculated by the guest because the readback call was never reached.
- Pinned source route supplied for this experiment: `Kernel/BlkDev/FileSysISO.HC` at commit `c26482bb6ad3f80106d28504ec5db3c6a360732c`, specifically `ISO1FileRead(CDrv *dv,U8 *cur_dir,U8 *filename,I64 *_size,I64 *_attr)` and Joliet filename decoding. The intended guest call was `ISO1FileRead(Let2Drv('U'),"/","HELLO.HC",&size,&attr)` with size/text/checksum validation. Source reference: https://raw.githubusercontent.com/cia-foundation/TempleOS/c26482bb6ad3f80106d28504ec5db3c6a360732c/Kernel/BlkDev/FileSysISO.HC

## Commands and interaction

QEMU command line is preserved in `command.txt`. It used the original ISO and the copied Joliet ISO at IDE indices 2 and 3, `readonly=on`, `-snapshot`, `-net none`, `-accel tcg`, and monitor TCP `127.0.0.1:4454`.

Guest interactions were prompt-by-prompt: decline the hard-drive install, decline the first-run tour, type the intended `Mount;` at the visible `T:/Home>` shell, inspect it, then submit it. The pre-submit capture actually shows lowercase `mount;`, followed by `ERROR: Undefined identifier at ";"` and a compiler exception trace; see `mount-typed-final.png`, `mount-error.png`, and enlarged `mount-error-zoom.png`. The previous Joliet run's successful pre-submit mount capture shows uppercase `Mount;` with an autocomplete match. This points to a likely case/input mismatch; the next bounded attempt will verify the uppercase entry and autocomplete before submitting. At that point this run stopped as required. No `DskPrt`, disk write, mount-device selection, file read, include, compile, or execution command was sent.

`guest-actions.txt` records the sequence. `boot-initial.png`, `install-no.png`, `tour-prompt.png`, `tour-no.png`, `mount-typed-final.png`, and the mount error captures preserve the visible states. `hmp-info-block.txt` records the block mapping. `hmp-quit.txt` records the monitor shutdown. `qemu-guest.log` and `qemu-version.txt` are included.

## Conclusion and next safe step

This run provides no evidence that the guest can read the Joliet file. It stopped before mount selection because lowercase `mount;` was visibly submitted, even though uppercase `Mount;` had worked in an earlier run. The next attempt should verify the intended capitalized command and its autocomplete match onscreen before submission, then proceed to device selection and the bounded readback only if the mount menu opens.

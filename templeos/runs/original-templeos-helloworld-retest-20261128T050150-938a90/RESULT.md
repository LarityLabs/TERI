# Original TempleOS HelloWorld compatibility retest

- Date: 2026-11-28 (America/New_York)
- Runtime: original TempleOS 5.03 under QEMU 11.1.3, TCG, `-snapshot`, `-net none`; this is not Aiwnios.
- ISO: `D:/TERI/templeos/iso/TempleOS_v5-03.ISO`, SHA-256 `3C68CA395D0B64F779F1FFA330E2685798B17862E3C36AE4E349537FD676B40B` (read-only CD-ROM input; not modified).
- Successful launch command: `command.txt`. An initial `-monitor stdio` launch exposed neither an operable monitor nor a visible guest window; details are in `attempt-1-control-failure.txt`. The controlled launch used HMP on loopback `127.0.0.1:4447`.
- Boot reached the live CD setup prompts. I answered `n` to install-to-hard-drive and `n` to the first-run tour. See `boot.png`.
- The corrected key mapping was confirmed: QEMU HMP `shift-apostrophe` sent the double quote. Exact HMP key commands are in `keystrokes.txt`.

## Result

The TempleOS editor opened a `HelloWorld.HC` buffer and accepted `Print("Hello, World!");`. Ctrl+S followed by Ctrl+Alt+X raised a TempleOS exception in `Drv:RedSeaAllocClus` while operating on the live-CD filesystem. The file-based compile/run therefore failed and is not counted as a pass.

A direct shell evaluation of the same harmless statement returned to the shell and visibly printed the `Hello, Wo…` prefix. The help overlay obscured the remainder of the line in `result.png`, so this screenshot does not independently confirm the entire greeting. It supports the corrected quote key and direct shell evaluation, but does not qualify the `HelloWorld.HC` save/compile/run path.

QEMU was closed through HMP `quit`; see `shutdown.txt`. No ISO, production HolyC source, baseline checkpoint, Aiwnios runtime, or shared status document was changed.

## Artifacts

- `boot.png` / `boot.ppm`: live CD setup prompt.
- `result.png` / `result.ppm`: screen after direct shell evaluation; the help overlay remains.
- `HelloWorld.HC`: host-side exact source reference; it was not transferred into the guest.
- `command.txt`, `keystrokes.txt`, `monitor-log.txt`, `qemu-guest.log`, and `shutdown.txt`: launch details and logs.

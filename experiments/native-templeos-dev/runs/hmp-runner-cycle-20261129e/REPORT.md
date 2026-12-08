# Wrapper QMP PNG screenshot smoke

Date: 2026-11-29 (America/New_York)

After confirming that QEMU 11.1.3's QMP schema accepts `screendump` with `filename` and `format` (`ppm` or `png`), the wrapper's `Screenshot` action was changed to use authenticated loopback QMP with PNG format. A fresh original TempleOS v5.03 run completed `Preflight`, `Prepare`, `Start`, `Screenshot`, `Stop`, and `Finalize`.

`evidence/readiness.png` is a valid 640x480 capture of the TempleOS install prompt; its SHA-256 is `99A091D354DBD632BF1156EF787B131E7AD50F788BD68BB4F0EDF3AC019FED06`. No guest keys or commands were sent, and no model or checkpoint was loaded. QEMU stopped cleanly through HMP. The original ISO and FAT32 helper base hashes were unchanged; the overlay passed `qemu-img check` and remained byte-identical to its prelaunch state (`9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85`).

This verifies only the wrapper's QMP PNG screenshot path and host lifecycle. HMP guest input, guest file access, HolyC execution, and inference require separate evidence.

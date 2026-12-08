# QMP screenshot recovery after HMP timeout

Date: 2026-11-29 (America/New_York)

This fresh wrapper run booted the original TempleOS v5.03 ISO in QEMU 11.1.3 with networking disabled, the ISO mounted read-only, and only a new QCOW2 overlay attached as writable storage. The HMP `screendump` request timed out after the configured 30-second response window with `timed out waiting for the QEMU HMP prompt`.

The separate loopback QMP endpoint remained responsive. Read-only `query-status` reported `running=true`; `query-commands` exposed `screendump`. A direct QMP `screendump` returned successfully and wrote a 640x480 PPM image (`readiness-qmp.ppm`, SHA-256 `9FD7CF7C16A47F48A77517F8D428808D9FA0133053AB645E6BA035D6A28800FB`). It visibly shows the TempleOS install prompt. No guest key or command was sent, and no model or checkpoint was loaded.

The wrapper's `Stop` found the HMP control endpoint unavailable and used its QMP `quit` fallback. `Finalize` passed: the TempleOS ISO and FAT32 helper base hashes were unchanged, and `qemu-img check` found no overlay errors. The unchanged overlay SHA-256 is `9BB8AE4526828B6F29BA5C1B56F9E19E264ACC0B3B8EA3CD3E1FAB47EE12CE85`.

This run confirms a QMP screenshot recovery path and clean shutdown only. HMP screenshot/keyboard behavior, guest shell commands, file access, and model inference are not established here. The next run moved `Screenshot` to QMP and verified the wrapper path.

# Original TempleOS wrapper lifecycle and QMP shutdown fallback

Date: 2026-11-29 (America/New_York)

The updated wrapper completed `Preflight`, `Prepare`, and `Start` against the original TempleOS v5.03 ISO with QEMU 11.1.3. The ISO was read-only, the helper FAT32 base disk was protected, and only the new QCOW2 overlay was writable. Guest networking was disabled. HMP and QMP were bound to separate loopback ports.

The wrapper reached `running` and reported the expected QEMU PID. A read-only HMP screenshot request timed out while the guest was booting; the proxy then stopped accepting control connections. No screenshot was produced, no guest key or command was sent, and no model, bundle, or checkpoint was loaded.

`Stop` detected the unavailable HMP proxy and used its QMP fallback. QEMU exited cleanly without force termination. `Finalize` verified that the TempleOS ISO and FAT32 base hashes were unchanged and that the overlay passed `qemu-img check`. The finalized overlay SHA-256 matches its prelaunch hash because the guest received no writes.

This is host lifecycle and protected-input integrity evidence only. It does not establish guest-visible output, guest file access, HolyC execution, model loading, or original TempleOS inference. The follow-up change to align the HMP client wait with the configured response timeout has not yet been re-exercised on the original guest.

See `run-state.json`, `run-result.json`, `evidence/qemu-command.txt`, `evidence/qemu-arguments.json`, `evidence/input-hashes-before.json`, `evidence/overlay-check-before.txt`, and `evidence/overlay-check-after.txt`.

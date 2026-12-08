# TERI host-only HMP proxy lifecycle

Date: 2026-11-29 (America/New_York)

Fresh QCOW2 overlay, unmodified TempleOS v5.03 ISO read-only, immutable helper base disk, QEMU 11.1.3, `-net none`, and loopback-only HMP were used. No guest keyboard commands, guest inference, or external networking were attempted.

`Prepare`, `Start`, `Status`, `Stop`, and `Finalize` completed successfully. QEMU PID 14248 and proxy PID 16804 exited; post-run checks found neither active. ISO and base hashes were unchanged; overlay check reported no errors. Finalized `proxy-ready.json` contains no ephemeral token and QEMU/proxy stdout/stderr logs were empty. Exact overlay is recorded in `evidence/qemu-command.txt` and `run-result.json`.

This is host lifecycle evidence only. It does not establish guest command delivery, guest-visible output, screen capture, inference, or original TempleOS compatibility. The later non-consuming listener-check revision was static-checked after this run; this retained run used the earlier readiness probe and is not retroactively reinterpreted.

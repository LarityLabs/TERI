# Paused PC monitor readiness probe

Date: 2026-11-29 (America/New_York)

This host-only probe launched QEMU 11.1.3 with `-machine pc`, `-S`, `-nodefaults`, `-display none`, `-net none`, and separate loopback HMP/QMP TCP endpoints. It attached no disk or ISO. The guest CPU remained paused; no guest instructions could run.

The first 15-second listener window did not observe the HMP port. QEMU remained alive and created no guest or disk state. The monitor endpoints appeared later; a direct QMP handshake, `qmp_capabilities`, and `quit` were accepted. QEMU PID 22868 then exited, and both monitor listeners disappeared. No force termination was used.

This run establishes only that the initial 15-second readiness window was insufficient for this launch. It does not isolate the exact startup delay, test a TempleOS guest, or qualify HMP guest commands. The preserved arguments and empty QEMU stdout/stderr are in `evidence/`.

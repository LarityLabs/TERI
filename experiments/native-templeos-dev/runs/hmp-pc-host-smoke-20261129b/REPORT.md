# Paused PC HMP proxy lifecycle smoke

Date: 2026-11-29 (America/New_York)

QEMU 11.1.3 was launched from the repository root with `-machine pc`, `-S`, `-nodefaults`, `-display none`, `-net none`, 128 MiB RAM, and loopback-only HMP and QMP listeners. No disk or ISO was attached. The virtual CPU remained paused, so no guest instructions executed.

The persistent HMP proxy attached to the exact QEMU PID and returned `info version` (`11.1.3`). An authenticated HMP `quit` returned `QUIT_SENT`; QEMU and the proxy both exited with code 0. The run result records `hmp_info_version_exit=0`, `hmp_quit_exit=0`, `qemu_alive_after=false`, `proxy_alive_after=false`, and no QMP fallback.

This confirms the host-only HMP proxy lifecycle on a paused PC machine. It does not establish TempleOS boot, input delivery, screenshot capture, guest output, file access, or inference. See `run-result.json`, `evidence/qemu-arguments.json`, `evidence/hmp-info-version.txt`, and `evidence/hmp-quit.txt`.

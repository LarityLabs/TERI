# Persistent QEMU HMP Proxy Smoke Report

Date: 2026-11-29 (America/New_York)
Scope: host-only monitor-control test in `.\.venv\Scripts\python.exe run_smoke.py
```

Evidence is in `evidence\result.json`, `evidence\proxy-ready.json`, `evidence\qemu-version.txt`, and `evidence\qemu-arguments.json`.

## Limits

This proves persistent HMP socket reuse for sequential host-only QEMU control requests and clean shutdown. It does not prove TempleOS boot, guest keyboard interaction, screen capture, guest command delivery, inference, or compatibility with the shared runner. The HMP service itself has no built-in authentication; this proxy adds an ephemeral token for its loopback control clients, so the QEMU HMP listener must remain bound to loopback and protected by process identity checks. The proxy handles clients serially; concurrent request semantics were not tested.

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


RUN = Path(__file__).resolve().parent.parent
REPO = Path(__file__).resolve().parents[4]
EVIDENCE = RUN / "evidence"
QEMU = REPO / "toolchain" / "msys64" / "ucrt64" / "bin" / "qemu-system-x86_64.exe"
OVERLAY = RUN / "helper-overlay.qcow2"
ISO = REPO / "templeos" / "iso" / "TempleOS_v5-03.ISO"
HMP_PORT = 11005


def main() -> None:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    args = [
        "-machine", "pc",
        "-m", "768M",
        "-smp", "1",
        "-accel", "tcg",
        "-cpu", "qemu64",
        "-boot", "order=d",
        "-drive", f"file={OVERLAY},format=qcow2,if=ide,index=0,media=disk",
        "-drive", f"file={ISO},format=raw,if=ide,index=2,media=cdrom,readonly=on",
        "-net", "none",
        "-display", "sdl",
        "-monitor", f"tcp:127.0.0.1:{HMP_PORT},server,nowait",
        "-L", str(REPO / "toolchain" / "msys64" / "ucrt64" / "share" / "qemu"),
        "-d", "guest_errors",
        "-D", str(EVIDENCE / "qemu-guest.log"),
    ]
    if not QEMU.is_file() or not OVERLAY.is_file() or not ISO.is_file():
        raise SystemExit("QEMU, overlay, or TempleOS ISO is missing")
    version_result = subprocess.run([str(QEMU), "--version"], check=True, capture_output=True, text=True)
    version = version_result.stdout or version_result.stderr
    (EVIDENCE / "qemu-args.json").write_text(json.dumps(args, indent=2) + "\n", encoding="utf-8")
    (EVIDENCE / "qemu-version.txt").write_text(version, encoding="utf-8")
    out = (EVIDENCE / "qemu.stdout.log").open("wb")
    err = (EVIDENCE / "qemu.stderr.log").open("wb")
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
    process = subprocess.Popen(
        [str(QEMU), *args], cwd=RUN, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
        creationflags=flags, close_fds=True,
    )
    out.close()
    err.close()
    (EVIDENCE / "qemu.pid").write_text(f"{process.pid}\n", encoding="ascii")
    print(json.dumps({"pid": process.pid, "hmp_port": HMP_PORT, "args": args}, indent=2))


if __name__ == "__main__":
    main()

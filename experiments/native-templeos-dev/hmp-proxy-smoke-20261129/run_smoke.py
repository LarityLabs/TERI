from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
QEMU = REPO / "toolchain" / "msys64" / "ucrt64" / "bin" / "qemu-system-x86_64.exe"
PROXY = HERE / "hmp_proxy.py"
EVIDENCE = HERE / "evidence"
READY = EVIDENCE / "proxy-ready.json"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()


def image_path(pid: int) -> str:
    if os.name != "nt":
        return ""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    open_process = kernel32.OpenProcess
    open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    open_process.restype = ctypes.c_void_p
    query = kernel32.QueryFullProcessImageNameW
    query.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_ulong)]
    query.restype = ctypes.c_int
    close = kernel32.CloseHandle
    close.argtypes = [ctypes.c_void_p]
    handle = open_process(0x1000, 0, pid)
    if not handle:
        raise OSError(ctypes.get_last_error(), "OpenProcess failed")
    try:
        size = ctypes.c_ulong(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        if not query(handle, 0, buf, ctypes.byref(size)):
            raise OSError(ctypes.get_last_error(), "QueryFullProcessImageNameW failed")
        return str(Path(buf.value).resolve())
    finally:
        close(handle)


def request(command: str) -> str:
    result = subprocess.run(
        [sys.executable, str(PROXY), "--request", str(READY), command],
        check=True,
        capture_output=True,
        timeout=15,
    )
    return result.stdout.decode("utf-8", "replace")


def clean_hmp_text(value: str) -> str:
    value = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", value)
    # HMP terminal echo can contain overstruck command characters. The
    # command echo occupies the first line; keep only the command result.
    lines = value.splitlines()
    if len(lines) > 1:
        lines = lines[1:]
    return "\n".join(lines).strip()


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    if not QEMU.is_file():
        raise SystemExit(f"QEMU executable not found: {QEMU}")
    READY.unlink(missing_ok=True)
    hmp_port = free_port()
    qmp_port = free_port()
    if hmp_port == qmp_port:
        qmp_port = free_port()
    args = [
        str(QEMU), "-machine", "none", "-nodefaults", "-display", "none",
        "-monitor", f"tcp:127.0.0.1:{hmp_port},server,nowait",
        "-qmp", f"tcp:127.0.0.1:{qmp_port},server,nowait",
    ]
    version = subprocess.run([str(QEMU), "--version"], check=True, capture_output=True, text=True, timeout=10)
    qemu_version = (version.stdout or version.stderr).strip()
    (EVIDENCE / "qemu-version.txt").write_text(qemu_version + "\n", encoding="utf-8")
    (EVIDENCE / "qemu-arguments.json").write_text(json.dumps(args, indent=2) + "\n", encoding="utf-8")

    with (EVIDENCE / "qemu.stdout.log").open("wb") as qout, (EVIDENCE / "qemu.stderr.log").open("wb") as qerr:
        qemu = subprocess.Popen(args, cwd=HERE, stdin=subprocess.DEVNULL, stdout=qout, stderr=qerr)
        proxy = None
        try:
            actual_exe = image_path(qemu.pid) if os.name == "nt" else str(QEMU)
            if os.path.normcase(actual_exe) != os.path.normcase(str(QEMU.resolve())):
                raise RuntimeError(f"QEMU PID/image mismatch: {qemu.pid} -> {actual_exe}")
            if "-machine" not in args or "none" not in args or f"127.0.0.1:{hmp_port}" not in args[args.index("-monitor") + 1]:
                raise RuntimeError("QEMU command identity check failed")

            proxy_args = [
                sys.executable, str(PROXY),
                "--qemu-host", "127.0.0.1",
                "--qemu-port", str(hmp_port),
                "--qemu-pid", str(qemu.pid),
                "--qemu-exe", str(QEMU),
                "--ready-file", str(READY),
                "--allowed-root", str(EVIDENCE),
            ]
            with (EVIDENCE / "proxy.stdout.log").open("wb") as pout, (EVIDENCE / "proxy.stderr.log").open("wb") as perr:
                proxy = subprocess.Popen(proxy_args, cwd=HERE, stdin=subprocess.DEVNULL, stdout=pout, stderr=perr)
                proxy_exe = image_path(proxy.pid) if os.name == "nt" else str(Path(sys.executable).resolve())
                if os.name == "nt" and os.path.normcase(proxy_exe) != os.path.normcase(str(Path(sys.executable).resolve())):
                    raise RuntimeError(f"proxy PID/image mismatch: {proxy.pid} -> {proxy_exe}")
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline and not READY.is_file():
                    if qemu.poll() is not None:
                        raise RuntimeError(f"QEMU exited early with {qemu.returncode}")
                    if proxy.poll() is not None:
                        raise RuntimeError(f"proxy exited early with {proxy.returncode}")
                    time.sleep(0.1)
                if not READY.is_file():
                    raise TimeoutError("proxy did not publish a ready file")
                ready = json.loads(READY.read_text(encoding="utf-8"))
                if ready["qemu_pid"] != qemu.pid or ready["qemu_port"] != hmp_port or ready["control_host"] != "127.0.0.1":
                    raise RuntimeError("proxy readiness identity check failed")

                version_reply = request("info version")
                version_number = qemu_version.split()[3]
                if version_number not in version_reply:
                    raise AssertionError(f"unexpected info version result: {version_reply!r}")
                status_reply = request("info status")
                if "running" not in status_reply.lower():
                    raise AssertionError(f"unexpected info status result: {status_reply!r}")
                # A third independent client request cleanly quits QEMU via the same retained HMP connection.
                quit_reply = request("quit")
                qemu.wait(timeout=10)
                proxy.wait(timeout=5)

        except Exception:
            # Prefer an authenticated HMP quit if the proxy is ready; QMP is a bounded fallback.
            if qemu.poll() is None and READY.is_file():
                try:
                    request("quit")
                    qemu.wait(timeout=5)
                except Exception:
                    pass
            if qemu.poll() is None:
                try:
                    with socket.create_connection(("127.0.0.1", qmp_port), timeout=2) as qmp:
                        greeting = qmp.recv(4096)
                        if b"QMP" in greeting:
                            qmp.sendall(b'{"execute":"qmp_capabilities"}\r\n')
                            time.sleep(0.1)
                            qmp.recv(4096)
                            qmp.sendall(b'{"execute":"quit"}\r\n')
                    qemu.wait(timeout=5)
                except Exception:
                    pass
            if qemu.poll() is None:
                raise RuntimeError("QEMU would not exit via HMP or fallback QMP; process was left running for inspection")
            if proxy is not None and proxy.poll() is None:
                proxy.wait(timeout=5)
            raise

    if qemu.poll() is None:
        raise RuntimeError("QEMU remained active after test")
    if proxy is None or proxy.poll() is None:
        raise RuntimeError("HMP proxy remained active after QEMU quit")
    result = {
        "schema": "teri-qemu-hmp-proxy-smoke-v1",
        "qemu_version": qemu_version,
        "python_version": sys.version,
        "qemu_pid": qemu.pid,
        "qemu_image_path": actual_exe,
        "qemu_arguments": args,
        "hmp_port": hmp_port,
        "qmp_fallback_port": qmp_port,
        "proxy_pid": proxy.pid,
        "proxy_image_path": proxy_exe,
        "proxy_control_host": ready["control_host"],
        "proxy_control_port": ready["control_port"],
        "commands": ["info version", "info status", "quit"],
        "info_version_response": clean_hmp_text(version_reply),
        "info_status_response": clean_hmp_text(status_reply),
        "quit_response_bytes": len(quit_reply),
        "qemu_exit_code": qemu.returncode,
        "proxy_exit_code": proxy.returncode,
        "qemu_sha256": sha256(QEMU),
        "proxy_sha256": sha256(PROXY),
        "smoke_sha256": sha256(Path(__file__)),
        "scope": "host-only QEMU machine-none monitor test; no TempleOS guest boot, no network exposure, no disk image",
    }
    (EVIDENCE / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    ready_for_record = dict(ready)
    ready_for_record["token"] = "<redacted after the smoke>"
    READY.write_text(json.dumps(ready_for_record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("qemu_version", "qemu_pid", "proxy_pid", "commands", "qemu_exit_code", "proxy_exit_code", "qemu_sha256", "proxy_sha256", "smoke_sha256")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Keep a single QEMU HMP connection open behind a loopback-only control socket.

The proxy accepts one authenticated HMP command per control connection. Its
default command allowlist is intentionally limited to the TERI test workflow.
"""

from __future__ import annotations

import argparse
import ctypes
import hmac
import json
import os
import re
import secrets
import socket
import struct
import sys
import threading
import time
from pathlib import Path


MAX_CONTROL_LINE = 4096
MAX_HMP_RESPONSE = 2 * 1024 * 1024
PROMPT = re.compile(rb"\(qemu\)\s*$")
ANSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")
DEFAULT_ALLOWED = {"info", "sendkey", "screendump", "quit"}


def process_image_path(pid: int) -> str:
    """Return a PID's executable path without shelling out on Windows."""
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
    close.restype = ctypes.c_int

    handle = open_process(0x1000, 0, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        raise OSError(ctypes.get_last_error(), f"cannot open QEMU PID {pid}")
    try:
        size = ctypes.c_ulong(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        if not query(handle, 0, buf, ctypes.byref(size)):
            raise OSError(ctypes.get_last_error(), f"cannot query image path for PID {pid}")
        return str(Path(buf.value).resolve())
    finally:
        close(handle)


def verify_process(pid: int, expected_exe: str) -> None:
    if pid <= 0:
        raise ValueError("qemu-pid must be positive")
    if os.name == "nt":
        actual = process_image_path(pid)
        if os.path.normcase(actual) != os.path.normcase(str(Path(expected_exe).resolve())):
            raise RuntimeError(f"PID {pid} image mismatch: expected {expected_exe!r}, got {actual!r}")
    else:
        os.kill(pid, 0)


def recv_to_prompt(sock: socket.socket, timeout: float) -> bytes:
    deadline = time.monotonic() + timeout
    data = bytearray()
    sock.settimeout(0.2)
    while time.monotonic() < deadline:
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            continue
        if not chunk:
            raise ConnectionError("QEMU closed its HMP connection before the prompt")
        data.extend(chunk)
        if len(data) > MAX_HMP_RESPONSE:
            raise ValueError("HMP response exceeded the configured size limit")
        if PROMPT.search(ANSI.sub(b"", data).rstrip()):
            return bytes(data)
    raise TimeoutError("timed out waiting for the QEMU HMP prompt")


def recv_until_close_or_idle(sock: socket.socket, timeout: float = 1.5) -> bytes:
    deadline = time.monotonic() + timeout
    data = bytearray()
    last_data = time.monotonic()
    sock.settimeout(0.1)
    while time.monotonic() < deadline:
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            if data and time.monotonic() - last_data >= 0.25:
                break
            continue
        if not chunk:
            break
        data.extend(chunk)
        last_data = time.monotonic()
        if len(data) > MAX_HMP_RESPONSE:
            break
    return bytes(data)


def wait_for_hmp_close(sock: socket.socket, timeout: float = 10.0) -> None:
    """Keep the monitor socket open while QEMU processes `quit`."""
    deadline = time.monotonic() + timeout
    sock.settimeout(0.2)
    while time.monotonic() < deadline:
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            continue
        except (ConnectionResetError, ConnectionAbortedError):
            return
        if not chunk:
            return
    raise TimeoutError("QEMU did not close HMP after the quit command")


def recv_line(conn: socket.socket, max_bytes: int = MAX_CONTROL_LINE) -> bytes:
    data = bytearray()
    while len(data) <= max_bytes:
        chunk = conn.recv(1)
        if not chunk:
            raise ConnectionError("control client closed before newline")
        if chunk == b"\n":
            return bytes(data).rstrip(b"\r")
        data.extend(chunk)
    raise ValueError("control line too long")


def send_frame(conn: socket.socket, payload: bytes) -> None:
    if len(payload) > MAX_HMP_RESPONSE:
        payload = b"ERROR: response exceeds frame size limit"
    conn.sendall(struct.pack("!I", len(payload)) + payload)


class Proxy:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.stop = threading.Event()
        self.hmp: socket.socket | None = None
        self.listener: socket.socket | None = None
        self.token = secrets.token_urlsafe(32)

    def connect_hmp(self) -> bytes:
        deadline = time.monotonic() + self.args.connect_timeout
        last_error: OSError | None = None
        while time.monotonic() < deadline:
            # QMP/HMP shutdown may happen while this proxy is retrying. Stop
            # promptly once the specifically authorized QEMU process exits.
            verify_process(self.args.qemu_pid, self.args.qemu_exe)
            try:
                sock = socket.create_connection((self.args.qemu_host, self.args.qemu_port), timeout=1)
                self.hmp = sock
                return recv_to_prompt(sock, self.args.response_timeout)
            except (OSError, TimeoutError) as exc:
                last_error = exc if isinstance(exc, OSError) else OSError(str(exc))
                if self.hmp:
                    self.hmp.close()
                    self.hmp = None
                time.sleep(0.2)
        raise TimeoutError(f"could not attach to QEMU HMP: {last_error}")

    def handle_client(self, conn: socket.socket) -> None:
        conn.settimeout(3.0)
        try:
            supplied = recv_line(conn, 256).decode("ascii", "strict")
            command = recv_line(conn).decode("utf-8", "strict").strip()
            if not hmac.compare_digest(supplied, self.token):
                send_frame(conn, b"ERROR: unauthorized")
                return
            if not command or "\x00" in command or "\n" in command or "\r" in command:
                send_frame(conn, b"ERROR: invalid command")
                return
            verb = command.split(None, 1)[0].lower()
            if verb not in self.args.allowed:
                send_frame(conn, f"ERROR: command {verb!r} is not allowed".encode("utf-8"))
                return
            if verb == "screendump":
                if not self.args.allowed_root:
                    send_frame(conn, b"ERROR: screendump requires --allowed-root")
                    return
                match = re.fullmatch(r'screendump\s+"?([^"\r\n]+?)"?', command, re.IGNORECASE)
                if not match:
                    send_frame(conn, b"ERROR: invalid screendump path")
                    return
                target = Path(match.group(1)).resolve()
                root = Path(self.args.allowed_root).resolve()
                try:
                    target.relative_to(root)
                except ValueError:
                    send_frame(conn, b"ERROR: screendump path is outside allowed root")
                    return

            if self.hmp is None:
                send_frame(conn, b"ERROR: QEMU monitor is disconnected")
                return
            self.hmp.sendall(command.encode("utf-8") + b"\n")
            if verb == "quit":
                wait_for_hmp_close(self.hmp, timeout=self.args.response_timeout)
                response = b"QUIT_SENT"
                send_frame(conn, response)
                self.stop.set()
            else:
                response = recv_to_prompt(self.hmp, self.args.response_timeout)
                send_frame(conn, response)
        except Exception as exc:  # return bounded diagnostics to the local controller
            try:
                send_frame(conn, f"ERROR: {type(exc).__name__}: {exc}".encode("utf-8", "replace"))
            except OSError:
                pass
            if isinstance(exc, (ConnectionError, OSError)):
                self.stop.set()
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def run(self) -> None:
        greeting = self.connect_hmp()
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", self.args.control_port))
        listener.listen(8)
        listener.settimeout(0.25)
        self.listener = listener
        ready = {
            "schema": "teri-qemu-hmp-proxy-ready-v1",
            "pid": os.getpid(),
            "qemu_pid": self.args.qemu_pid,
            "qemu_exe": str(Path(self.args.qemu_exe).resolve()),
            "qemu_host": self.args.qemu_host,
            "qemu_port": self.args.qemu_port,
            "control_host": "127.0.0.1",
            "control_port": listener.getsockname()[1],
            "token": self.token,
            "response_timeout": self.args.response_timeout,
            "greeting_bytes": len(greeting),
        }
        ready_path = Path(self.args.ready_file)
        ready_path.parent.mkdir(parents=True, exist_ok=True)
        ready_path.write_text(json.dumps(ready, indent=2) + "\n", encoding="utf-8")
        while not self.stop.is_set():
            try:
                conn, _ = listener.accept()
            except socket.timeout:
                continue
            self.handle_client(conn)
        listener.close()
        self.listener = None
        if self.hmp:
            try:
                self.hmp.close()
            except OSError:
                pass
            self.hmp = None


def client_request(ready_path: Path, command: str) -> bytes:
    ready = json.loads(ready_path.read_text(encoding="utf-8"))
    if ready.get("control_host") != "127.0.0.1":
        raise ValueError("refusing a non-loopback control endpoint")
    conn = socket.create_connection(("127.0.0.1", int(ready["control_port"])), timeout=5)
    try:
        conn.settimeout(max(10.0, float(ready.get("response_timeout", 8.0)) + 5.0))
        conn.sendall(ready["token"].encode("ascii") + b"\n" + command.encode("utf-8") + b"\n")
        header = recv_exact(conn, 4)
        size = struct.unpack("!I", header)[0]
        if size > MAX_HMP_RESPONSE:
            raise ValueError(f"proxy response too large: {size}")
        return recv_exact(conn, size)
    finally:
        conn.close()


def recv_exact(sock: socket.socket, count: int) -> bytes:
    out = bytearray()
    while len(out) < count:
        block = sock.recv(count - len(out))
        if not block:
            raise ConnectionError("control proxy closed before sending the full response")
        out.extend(block)
    return bytes(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--qemu-host", default="127.0.0.1")
    parser.add_argument("--qemu-port", type=int)
    parser.add_argument("--qemu-pid", type=int)
    parser.add_argument("--qemu-exe")
    parser.add_argument("--control-port", type=int, default=0)
    parser.add_argument("--ready-file")
    parser.add_argument("--allowed-root")
    parser.add_argument("--allowed", default=",".join(sorted(DEFAULT_ALLOWED)))
    parser.add_argument("--connect-timeout", type=float, default=15)
    parser.add_argument("--response-timeout", type=float, default=8)
    parser.add_argument("--request", nargs=2, metavar=("READY_JSON", "COMMAND"))
    args = parser.parse_args()

    if args.request:
        try:
            payload = client_request(Path(args.request[0]), args.request[1])
        except Exception as exc:
            print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        sys.stdout.buffer.write(payload)
        return 0 if not payload.startswith(b"ERROR:") else 1

    if not args.qemu_port or not args.qemu_pid or not args.qemu_exe or not args.ready_file:
        parser.error("proxy mode requires --qemu-port, --qemu-pid, --qemu-exe and --ready-file")
    if args.qemu_host not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("QEMU HMP may only be attached over loopback")
    args.allowed = {item.strip().lower() for item in args.allowed.split(",") if item.strip()}
    if not args.allowed.issubset(DEFAULT_ALLOWED):
        parser.error(f"allowed commands must be a subset of {sorted(DEFAULT_ALLOWED)}")
    proxy = Proxy(args)
    try:
        proxy.run()
    except Exception as exc:
        print(f"proxy failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

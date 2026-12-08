from __future__ import annotations

import argparse
import socket
import time
from pathlib import Path


def receive_available(sock: socket.socket) -> bytes:
    sock.setblocking(False)
    chunks = []
    try:
        while True:
            try:
                chunk = sock.recv(65536)
            except BlockingIOError:
                break
            except ConnectionResetError:
                break
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        sock.setblocking(True)
    return b"".join(chunks)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=11001)
    parser.add_argument("--commands", required=True)
    parser.add_argument("--transcript", required=True)
    parser.add_argument("--connect-timeout", type=float, default=20)
    args = parser.parse_args()
    deadline = time.monotonic() + args.connect_timeout
    sock = None
    while time.monotonic() < deadline:
        try:
            sock = socket.create_connection(("127.0.0.1", args.port), timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    if sock is None:
        raise SystemExit(f"HMP port {args.port} did not open")
    log = bytearray()
    time.sleep(0.2)
    try:
        log.extend(receive_available(sock))
    except OSError:
        pass
    for line in Path(args.commands).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("wait "):
            time.sleep(float(line[5:]))
            log.extend(receive_available(sock))
        elif line.startswith("sendkey "):
            sock.sendall((line + "\n").encode("ascii"))
            time.sleep(0.12)
            log.extend(receive_available(sock))
        else:
            sock.sendall((line + "\n").encode("utf-8"))
            time.sleep(0.3)
            log.extend(receive_available(sock))
    time.sleep(0.2)
    log.extend(receive_available(sock))
    sock.close()
    Path(args.transcript).write_bytes(bytes(log))
    print(f"Wrote {len(log)} transcript bytes to {args.transcript}")


if __name__ == "__main__":
    main()

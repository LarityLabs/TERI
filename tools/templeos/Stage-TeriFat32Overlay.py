#!/usr/bin/env python3
"""Stage explicitly named files into the root of a verified TERI helper overlay.

All block writes go through a private qemu-nbd process attached to a QCOW2
overlay. The preserved raw helper image is opened as a backing file only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r".")
BASE = ROOT / "templeos/runs/original-templeos-blkread-joliet-probe-20261128T074146-e70db2/helper-fat32.raw"
BASE_SHA256 = "7D9407DB8FEDF1A4518568663DF2C9A49EC01F6133748543D9D1C78B12FA4695"
SECTOR = 512
MAX_FILE = 16 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
NBD_OPT_MAGIC = 0x49484156454F5054
NBD_REQUEST_MAGIC = 0x25609513
NBD_REPLY_MAGIC = 0x67446698


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest().upper()


def run_checked(argv: list[str]) -> str:
    p = subprocess.run(argv, check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode:
        raise RuntimeError(f"Command failed ({p.returncode}): {argv!r}\n{p.stdout}")
    return p.stdout.strip()


def inside(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def recv_exact(sock: socket.socket, count: int) -> bytes:
    out = bytearray()
    while len(out) < count:
        part = sock.recv(count - len(out))
        if not part:
            raise EOFError("NBD server closed the connection")
        out.extend(part)
    return bytes(out)


class NBD:
    def __init__(self, port: int):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=8)
        try:
            self.sock.settimeout(30)
            greeting = recv_exact(self.sock, 18)
            if greeting[:8] != b"NBDMAGIC" or greeting[8:16] != b"IHAVEOPT":
                raise RuntimeError("Unexpected NBD handshake")
            self.sock.sendall(struct.pack("!I", 1))
            self.sock.sendall(struct.pack("!QII", NBD_OPT_MAGIC, 1, 0))
            data = recv_exact(self.sock, 10)
            self.size = struct.unpack("!Q", data[:8])[0]
            recv_exact(self.sock, 124)
            self.handle = 1
        except Exception:
            self.sock.close()
            raise

    def req(self, command: int, offset: int = 0, count: int = 0, data: bytes = b"") -> bytes:
        h = self.handle
        self.handle += 1
        self.sock.sendall(struct.pack("!IHHQQI", NBD_REQUEST_MAGIC, 0, command, h, offset, count) + data)
        magic, error, reply_handle = struct.unpack("!IIQ", recv_exact(self.sock, 16))
        if magic != NBD_REPLY_MAGIC or error or reply_handle != h:
            raise RuntimeError(f"NBD request failed: magic={magic:x} error={error} handle={reply_handle}")
        return recv_exact(self.sock, count) if command == 0 else b""

    def read(self, offset: int, count: int) -> bytes:
        return self.req(0, offset, count)

    def write(self, offset: int, data: bytes) -> None:
        self.req(1, offset, len(data), data)

    def close(self) -> None:
        # NBD_CMD_DISC is intentionally one-way; the server closes without a reply.
        h = self.handle
        self.handle += 1
        try:
            self.sock.sendall(struct.pack("!IHHQQI", NBD_REQUEST_MAGIC, 0, 2, h, 0, 0))
        finally:
            self.sock.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--overlay", required=True, type=Path, help="Existing QCOW2 overlay (must be inside .)")
    ap.add_argument("--qemu-nbd", type=Path, help="qemu-nbd.exe; defaults to TERI's bundled QEMU")
    ap.add_argument("--manifest", type=Path, help="Manifest path; defaults beside the overlay")
    ap.add_argument("--file", action="append", required=True, metavar="ALIAS=PATH",
                    help="Explicit uppercase padded 8.3 root alias (11 chars, e.g. 'TLMTEST HC ') and source path")
    args = ap.parse_args()

    root = ROOT.resolve(strict=True)
    expected_base = BASE.resolve(strict=True)
    overlay = args.overlay.resolve(strict=True)
    if not inside(overlay, root) or overlay == expected_base or overlay.suffix.lower() != ".qcow2":
        raise ValueError("Overlay must be an existing .qcow2 file inside . and cannot be the backing image")
    if overlay == expected_base or expected_base.suffix.lower() != ".raw":
        raise ValueError("Resolved preserved helper backing path is unsafe")
    base_before = sha256(expected_base)
    if base_before != BASE_SHA256 or expected_base.stat().st_size != 64 * 1024 * 1024:
        raise ValueError("Preserved helper-fat32.raw size/hash does not match pinned expectation")
    qemu_img = ROOT / "toolchain/msys64/ucrt64/bin/qemu-img.exe"
    nbd_exe = args.qemu_nbd.resolve(strict=True) if args.qemu_nbd else ROOT / "toolchain/msys64/ucrt64/bin/qemu-nbd.exe"
    if not qemu_img.is_file() or not nbd_exe.is_file() or not inside(nbd_exe, root):
        raise FileNotFoundError("Bundled qemu-img/qemu-nbd executable missing")
    run_checked([str(qemu_img), "check", str(overlay)])
    info = json.loads(run_checked([str(qemu_img), "info", "--output=json", str(overlay)]))
    backing_value = Path(info.get("backing-filename", ""))
    if not backing_value.is_absolute():
        backing_value = overlay.parent / backing_value
    backing = backing_value.resolve(strict=True)
    if backing != expected_base or info.get("backing-filename-format") != "raw":
        raise ValueError(f"Overlay backing mismatch: {backing}; expected {expected_base} (raw)")
    if info.get("format") != "qcow2":
        raise ValueError("Input image is not QCOW2")

    items: list[tuple[str, Path, bytes]] = []
    aliases: set[bytes] = set()
    total = 0
    for spec in args.file:
        if "=" not in spec:
            raise ValueError(f"Expected ALIAS=PATH: {spec!r}")
        alias_text, source_text = spec.split("=", 1)
        try:
            alias = alias_text.encode("ascii")
        except UnicodeEncodeError as e:
            raise ValueError("Aliases must be ASCII") from e
        if len(alias) != 11:
            raise ValueError("Alias must be exactly 11 ASCII bytes in padded FAT 8.3 form")
        base_part, ext_part = alias[:8], alias[8:]
        base_name, ext_name = base_part.rstrip(b" "), ext_part.rstrip(b" ")
        valid_chars = rb"[A-Z0-9_~$%'-]+"
        if (not base_name or not re.fullmatch(valid_chars, base_name)
                or b" " in base_name or not re.fullmatch(rb"[A-Z0-9_~$%'-]{0,3}", ext_name)
                or b" " in ext_name or base_part != base_name.ljust(8, b" ")
                or ext_part != ext_name.ljust(3, b" ")):
            raise ValueError("Alias must be uppercase padded FAT 8.3 (base padded to 8, extension padded to 3)")
        if alias in aliases:
            raise ValueError(f"Duplicate alias: {alias_text!r}")
        aliases.add(alias)
        source = Path(source_text).resolve(strict=True)
        if not source.is_file() or not inside(source, root):
            raise ValueError(f"Source must be a regular file inside .: {source}")
        source_size = source.stat().st_size
        if not 0 < source_size <= MAX_FILE:
            raise ValueError(f"File size must be 1..{MAX_FILE} bytes: {source}")
        data = source.read_bytes()
        if len(data) != source_size:
            raise RuntimeError(f"Source size changed while reading: {source}")
        total += len(data)
        if total > MAX_TOTAL:
            raise ValueError(f"Total staged payload exceeds {MAX_TOTAL} bytes")
        items.append((alias_text, source, data))

    manifest = args.manifest.resolve() if args.manifest else overlay.with_name("fat32-stage-manifest.json")
    protected_paths = {expected_base, overlay, *(source for _, source, _ in items)}
    if not inside(manifest, root) or manifest in protected_paths:
        raise ValueError("Manifest must be inside .")
    if manifest.exists():
        raise FileExistsError(f"Refusing to overwrite manifest: {manifest}")
    overlay_before = sha256(overlay)

    # Pick a local port, then own and later reap exactly the qemu-nbd child we start.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    child = subprocess.Popen([str(nbd_exe), "--verbose", "--shared=1", "--bind=127.0.0.1",
                              f"--port={port}", "--format=qcow2", str(overlay)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nbd = None
    try:
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if child.poll() is not None:
                raise RuntimeError(f"qemu-nbd exited early with status {child.returncode}")
            try:
                nbd = NBD(port)
                break
            except (OSError, EOFError):
                time.sleep(0.15)
        if nbd is None:
            raise TimeoutError("Timed out connecting to the owned qemu-nbd process")
        if nbd.size != 64 * 1024 * 1024:
            raise ValueError(f"Export size {nbd.size} differs from preserved helper size")

        print("NBD connected; inspecting FAT32 metadata", flush=True)
        mbr = nbd.read(0, SECTOR)
        if mbr[510:512] != b"\x55\xaa":
            raise ValueError("Invalid MBR signature")
        part = mbr[446:462]
        pstart, pcount = struct.unpack_from("<II", part, 8)
        if not pstart or not pcount or pstart + pcount > nbd.size // SECTOR:
            raise ValueError("Invalid MBR partition bounds")
        vbr = nbd.read(pstart * SECTOR, SECTOR)
        if vbr[510:512] != b"\x55\xaa" or vbr[82:87] != b"FAT32":
            raise ValueError("Partition is not a FAT32 volume")
        bps = struct.unpack_from("<H", vbr, 11)[0]
        spc, reserved, nfats = vbr[13], struct.unpack_from("<H", vbr, 14)[0], vbr[16]
        fatsz, root_cluster = struct.unpack_from("<I", vbr, 36)[0], struct.unpack_from("<I", vbr, 44)[0]
        if bps != SECTOR or not spc or spc & (spc - 1) or nfats != 2 or not fatsz:
            raise ValueError("Unsupported FAT32 geometry")
        fat_start = pstart + reserved
        data_start = fat_start + nfats * fatsz
        fat_bytes = nbd.read(fat_start * SECTOR, fatsz * SECTOR)
        if fat_bytes != nbd.read((fat_start + fatsz) * SECTOR, fatsz * SECTOR):
            raise ValueError("FAT mirrors differ before staging")
        fat = bytearray(fat_bytes)

        def fatval(c: int) -> int:
            return struct.unpack_from("<I", fat, c * 4)[0] & 0x0FFFFFFF

        def follow(first: int) -> list[int]:
            chain: list[int] = []
            c = first
            while 2 <= c < 0x0FFFFFF8 and c not in chain:
                chain.append(c)
                c = fatval(c)
            if not chain or c < 0x0FFFFFF8:
                raise ValueError(f"Invalid or cyclic FAT chain starting at {first}")
            return chain

        root_chain = follow(root_cluster)
        cluster_bytes = spc * SECTOR
        root_buf = bytearray().join(nbd.read((data_start + (c - 2) * spc) * SECTOR, cluster_bytes) for c in root_chain)
        root_entries: dict[bytes, tuple[int, bytes]] = {}
        free_slots: list[int] = []
        end_seen = False
        for off in range(0, len(root_buf), 32):
            ent = bytes(root_buf[off:off + 32])
            if end_seen or ent[0] in (0, 0xE5):
                free_slots.append(off)
                if ent[0] == 0:
                    end_seen = True
                continue
            if ent[11] != 0x0F and not (ent[11] & 0x08):
                root_entries[ent[:11]] = (off, ent)
        for alias_text, _, _ in items:
            alias = alias_text.encode("ascii")
            if alias in root_entries:
                raise FileExistsError(f"Refusing to overwrite existing root alias {alias_text!r}")
        if len(free_slots) < len(items):
            raise ValueError("Root directory has insufficient existing free entries; extension is not supported")

        free_cursor = 2
        touched: set[int] = set()
        allocations: list[dict] = []
        date = datetime.now(timezone.utc)
        dos_date = ((date.year - 1980) << 9) | (date.month << 5) | date.day
        dos_time = (date.hour << 11) | (date.minute << 5) | (date.second // 2)
        cluster_count = len(fat) // 4
        for idx, (alias_text, source, data) in enumerate(items):
            needed = (len(data) + cluster_bytes - 1) // cluster_bytes
            chain: list[int] = []
            while len(chain) < needed:
                while free_cursor < cluster_count and fatval(free_cursor) != 0:
                    free_cursor += 1
                if free_cursor >= cluster_count:
                    raise ValueError("Not enough free FAT32 clusters")
                chain.append(free_cursor)
                free_cursor += 1
            for i, cluster in enumerate(chain):
                nxt = chain[i + 1] if i + 1 < len(chain) else 0x0FFFFFFF
                struct.pack_into("<I", fat, cluster * 4, nxt)
                touched.add((cluster * 4) // SECTOR)
                chunk = data[i * cluster_bytes:(i + 1) * cluster_bytes].ljust(cluster_bytes, b"\0")
                nbd.write((data_start + (cluster - 2) * spc) * SECTOR, chunk)
            off = free_slots[idx]
            ent = bytearray(32)
            ent[:11] = alias_text.encode("ascii")
            ent[11] = 0x20
            struct.pack_into("<H", ent, 14, dos_time)
            struct.pack_into("<H", ent, 16, dos_date)
            struct.pack_into("<H", ent, 18, dos_date)
            struct.pack_into("<H", ent, 20, chain[0] >> 16)
            struct.pack_into("<H", ent, 22, dos_time)
            struct.pack_into("<H", ent, 24, dos_date)
            struct.pack_into("<H", ent, 26, chain[0] & 0xFFFF)
            struct.pack_into("<I", ent, 28, len(data))
            root_buf[off:off + 32] = ent
            allocations.append({"alias": alias_text, "source_path": str(source), "size": len(data),
                                "sha256": hashlib.sha256(data).hexdigest().upper(), "directory_offset": off,
                                "first_cluster": chain[0], "clusters": chain})
        print(f"Writing {len(items)} named files ({total} payload bytes) to QCOW2 overlay", flush=True)
        # Preserve a zero end marker after newly filled entries if one was present.
        after_slot = free_slots[len(items) - 1] + 32
        if after_slot + 32 <= len(root_buf) and root_buf[after_slot] == 0:
            root_buf[after_slot] = 0
        for i, cluster in enumerate(root_chain):
            nbd.write((data_start + (cluster - 2) * spc) * SECTOR,
                      bytes(root_buf[i * cluster_bytes:(i + 1) * cluster_bytes]))
        for copy in range(nfats):
            for sec in sorted(touched):
                nbd.write((fat_start + copy * fatsz + sec) * SECTOR,
                          bytes(fat[sec * SECTOR:(sec + 1) * SECTOR]))
        nbd.req(3)
        print("Writes flushed; verifying FAT mirrors, chains and exact payload readback", flush=True)

        # Verify from fresh reads: mirror equality, directory records, full chains, exact bytes and hashes.
        fat_a = nbd.read(fat_start * SECTOR, fatsz * SECTOR)
        fat_b = nbd.read((fat_start + fatsz) * SECTOR, fatsz * SECTOR)
        if fat_a != fat_b:
            raise RuntimeError("FAT mirror verification failed")
        def val2(c: int) -> int:
            return struct.unpack_from("<I", fat_a, c * 4)[0] & 0x0FFFFFFF
        root_after = bytearray().join(nbd.read((data_start + (c - 2) * spc) * SECTOR, cluster_bytes) for c in root_chain)
        for rec, (_, _, data) in zip(allocations, items):
            ent = root_after[rec["directory_offset"]:rec["directory_offset"] + 32]
            first = (struct.unpack_from("<H", ent, 20)[0] << 16) | struct.unpack_from("<H", ent, 26)[0]
            if ent[:11] != rec["alias"].encode("ascii") or struct.unpack_from("<I", ent, 28)[0] != len(data) or first != rec["first_cluster"]:
                raise RuntimeError(f"Directory entry mismatch for {rec['alias']}")
            verified_chain: list[int] = []
            c = first
            while 2 <= c < 0x0FFFFFF8 and c not in verified_chain:
                verified_chain.append(c)
                c = val2(c)
            if c < 0x0FFFFFF8 or verified_chain != rec["clusters"]:
                raise RuntimeError(f"FAT chain mismatch for {rec['alias']}")
            readback = b"".join(nbd.read((data_start + (c - 2) * spc) * SECTOR, cluster_bytes) for c in verified_chain)[:len(data)]
            if readback != data or hashlib.sha256(readback).hexdigest().upper() != rec["sha256"]:
                raise RuntimeError(f"Payload readback mismatch for {rec['alias']}")
            rec["readback_exact"] = True
        nbd.close()
        nbd = None
    finally:
        if nbd is not None:
            try:
                nbd.close()
            except Exception:
                pass
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)

    base_after = sha256(expected_base)
    if base_after != base_before or base_after != BASE_SHA256:
        raise RuntimeError("Protected base image hash changed")
    run_checked([str(qemu_img), "check", str(overlay)])
    overlay_after = sha256(overlay)
    manifest_obj = {
        "schema": "teri-fat32-overlay-stage-v1", "created_utc": datetime.now(timezone.utc).isoformat(),
        "workspace": str(root), "overlay_path": str(overlay), "overlay_sha256_before": overlay_before,
        "overlay_sha256_after": overlay_after, "base_path": str(expected_base), "base_sha256_before": base_before,
        "base_sha256_after": base_after, "base_unchanged": base_before == base_after,
        "qemu_nbd_path": str(nbd_exe), "qemu_nbd_version": run_checked([str(nbd_exe), "--version"]),
        "qemu_img_path": str(qemu_img), "qemu_img_version": run_checked([str(qemu_img), "--version"]),
        "qemu_img_check": run_checked([str(qemu_img), "check", str(overlay)]),
        "export_bytes": 64 * 1024 * 1024, "partition_start_lba": pstart, "partition_sectors": pcount,
        "bytes_per_sector": bps, "sectors_per_cluster": spc, "fat_copies": nfats, "fat_sectors": fatsz,
        "root_cluster": root_cluster, "root_chain": root_chain, "fat_mirror_equal_after": True,
        "fat_sectors_changed": sorted(touched), "files": allocations,
        "writes_only_to_qcow2_overlay": True,
        "limitations": ["Root-directory extension is unsupported.", "Alias format is explicit uppercase FAT 8.3 only.",
                        "This validates host-side FAT structures/readback; it does not validate guest OS reads."]
    }
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(manifest_obj, f, indent=2)
        f.write("\n")
    print(json.dumps(manifest_obj, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)

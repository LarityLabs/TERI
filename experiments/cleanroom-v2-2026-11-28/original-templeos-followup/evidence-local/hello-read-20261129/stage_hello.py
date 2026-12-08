import hashlib
import json
import struct
import sys
from pathlib import Path

port = int(sys.argv[1])
payload_path = Path(__file__).with_name("Hello.HC")
payload = payload_path.read_bytes()
sector = 512
NBD_OPT_MAGIC = 0x49484156454F5054
NBD_REQUEST_MAGIC = 0x25609513
NBD_REPLY_MAGIC = 0x67446698
NBD_CMD_READ = 0
NBD_CMD_WRITE = 1
NBD_CMD_DISC = 2
NBD_CMD_FLUSH = 3


def recv_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise EOFError("NBD server closed")
        data.extend(chunk)
    return bytes(data)


class NBD:
    def __init__(self):
        import socket

        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.sock.settimeout(30)
        greeting = recv_exact(self.sock, 18)
        assert greeting[:8] == b"NBDMAGIC" and greeting[8:16] == b"IHAVEOPT", greeting
        self.sock.sendall(struct.pack("!I", 1))
        self.sock.sendall(struct.pack("!QII", NBD_OPT_MAGIC, 1, 0))
        info = recv_exact(self.sock, 10)
        self.size = struct.unpack("!Q", info[:8])[0]
        recv_exact(self.sock, 124)
        self.handle = 1

    def request(self, command, offset=0, length=0, data=b""):
        handle = self.handle
        self.handle += 1
        self.sock.sendall(
            struct.pack("!IHHQQI", NBD_REQUEST_MAGIC, 0, command, handle, offset, length)
            + data
        )
        reply = recv_exact(self.sock, 16)
        magic, error, returned_handle = struct.unpack("!IIQ", reply)
        assert magic == NBD_REPLY_MAGIC and error == 0 and returned_handle == handle, (
            magic, error, returned_handle, handle, command, offset
        )
        return recv_exact(self.sock, length) if command == NBD_CMD_READ else b""

    def read(self, offset, length):
        return self.request(NBD_CMD_READ, offset, length)

    def write(self, offset, data):
        self.request(NBD_CMD_WRITE, offset, len(data), data)

    def flush(self):
        self.request(NBD_CMD_FLUSH)

    def close(self):
        try:
            self.request(NBD_CMD_DISC)
        except Exception:
            pass
        self.sock.close()


nbd = NBD()
assert nbd.size == 64 * 1024 * 1024, nbd.size
mbr = nbd.read(0, sector)
assert mbr[510:512] == b"\x55\xaa"
partition = mbr[446:462]
partition_start = struct.unpack_from("<I", partition, 8)[0]
partition_sectors = struct.unpack_from("<I", partition, 12)[0]
vbr = nbd.read(partition_start * sector, sector)
assert vbr[510:512] == b"\x55\xaa" and vbr[82:87] == b"FAT32"
assert struct.unpack_from("<H", vbr, 11)[0] == sector
sectors_per_cluster = vbr[13]
reserved_sectors = struct.unpack_from("<H", vbr, 14)[0]
fat_count = vbr[16]
fat_sectors = struct.unpack_from("<I", vbr, 36)[0]
root_cluster = struct.unpack_from("<I", vbr, 44)[0]
fat_start = partition_start + reserved_sectors
data_start = fat_start + fat_count * fat_sectors
fat_bytes = nbd.read(fat_start * sector, fat_sectors * sector)
fat_copy_2 = nbd.read((fat_start + fat_sectors) * sector, fat_sectors * sector)
assert fat_bytes == fat_copy_2, "FAT copies differ before stage"
fat = bytearray(fat_bytes)


def fat_value(cluster):
    return struct.unpack_from("<I", fat, cluster * 4)[0] & 0x0FFFFFFF


def cluster_chain(first):
    chain = []
    current = first
    while 2 <= current < 0x0FFFFFF8 and current not in chain:
        chain.append(current)
        current = fat_value(current)
    return chain


root_chain = cluster_chain(root_cluster)
root_buffer = bytearray()
for cluster in root_chain:
    root_buffer.extend(
        nbd.read((data_start + (cluster - 2) * sectors_per_cluster) * sector,
                 sectors_per_cluster * sector)
    )
alias = b"HELLO   HC "
assert len(alias) == 11
directory_entries = []
free_slots = []
for offset in range(0, len(root_buffer), 32):
    entry = bytes(root_buffer[offset:offset + 32])
    if not entry or entry[0] == 0:
        free_slots.append(offset)
        break
    if entry[0] == 0xE5:
        free_slots.append(offset)
    else:
        directory_entries.append((offset, entry))
assert alias not in {entry[:11] for _, entry in directory_entries}, "HELLO.HC already exists"
assert free_slots, "no free root directory entry"

required_clusters = (len(payload) + sectors_per_cluster * sector - 1) // (sectors_per_cluster * sector)
allocated = []
cursor = 2
while len(allocated) < required_clusters:
    if fat_value(cursor) == 0:
        allocated.append(cursor)
    cursor += 1
assert allocated
touched_fat_sectors = set()
for index, cluster in enumerate(allocated):
    next_cluster = allocated[index + 1] if index + 1 < len(allocated) else 0x0FFFFFFF
    struct.pack_into("<I", fat, cluster * 4, next_cluster)
    touched_fat_sectors.add((cluster * 4) // sector)
    chunk = payload[index * sectors_per_cluster * sector:(index + 1) * sectors_per_cluster * sector]
    nbd.write((data_start + (cluster - 2) * sectors_per_cluster) * sector,
              chunk.ljust(sectors_per_cluster * sector, b"\0"))

entry_offset = free_slots[0]
entry = bytearray(32)
entry[:11] = alias
entry[11] = 0x20
struct.pack_into("<H", entry, 20, (allocated[0] >> 16) & 0xFFFF)
struct.pack_into("<H", entry, 26, allocated[0] & 0xFFFF)
struct.pack_into("<I", entry, 28, len(payload))
root_buffer[entry_offset:entry_offset + 32] = entry
nbd.write((data_start + (root_cluster - 2) * sectors_per_cluster) * sector,
          bytes(root_buffer[:sectors_per_cluster * sector]))
for copy_index in range(fat_count):
    for fat_sector_index in sorted(touched_fat_sectors):
        start = fat_sector_index * sector
        nbd.write((fat_start + copy_index * fat_sectors) * sector + start,
                  bytes(fat[start:start + sector]))
nbd.flush()

# Independent readback from the NBD export: entry, both FAT copies, chain, and payload.
fat_after = nbd.read(fat_start * sector, fat_sectors * sector)
fat_copy_2_after = nbd.read((fat_start + fat_sectors) * sector, fat_sectors * sector)
assert fat_after == fat_copy_2_after, "FAT mirrors differ after stage"
root_after = nbd.read((data_start + (root_cluster - 2) * sectors_per_cluster) * sector,
                      sectors_per_cluster * sector)
read_entry = root_after[entry_offset:entry_offset + 32]
assert read_entry[:11] == alias
assert struct.unpack_from("<I", read_entry, 28)[0] == len(payload)
first_cluster = ((struct.unpack_from("<H", read_entry, 20)[0] << 16)
                 | struct.unpack_from("<H", read_entry, 26)[0])
assert first_cluster == allocated[0]

def fat_after_value(cluster):
    return struct.unpack_from("<I", fat_after, cluster * 4)[0] & 0x0FFFFFFF

read_chain = []
current = first_cluster
while 2 <= current < 0x0FFFFFF8 and current not in read_chain:
    read_chain.append(current)
    current = fat_after_value(current)
assert read_chain == allocated
readback = bytearray()
for cluster in read_chain:
    readback.extend(nbd.read((data_start + (cluster - 2) * sectors_per_cluster) * sector,
                             sectors_per_cluster * sector))
assert bytes(readback[:len(payload)]) == payload
payload_sha256 = hashlib.sha256(payload).hexdigest().upper()
assert hashlib.sha256(readback[:len(payload)]).hexdigest().upper() == payload_sha256
nbd.close()

result = {
    "filesystem": "FAT32",
    "partition_start_lba": partition_start,
    "partition_sectors": partition_sectors,
    "sectors_per_cluster": sectors_per_cluster,
    "fat_copies_equal_after_stage": True,
    "directory_alias_8_3": alias.decode("ascii"),
    "directory_entry_offset": entry_offset,
    "directory_entry_hex": read_entry.hex().upper(),
    "file_name_for_guest": "C:/Hello.HC",
    "file_bytes": len(payload),
    "file_sha256": payload_sha256,
    "first_cluster": first_cluster,
    "cluster_chain": read_chain,
    "independent_readback_exact": True,
    "payload_text": payload.decode("ascii").rstrip("\r\n"),
    "touched_fat_sectors_per_copy": sorted(touched_fat_sectors),
}
(payload_path.parent / "stage-validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, indent=2))

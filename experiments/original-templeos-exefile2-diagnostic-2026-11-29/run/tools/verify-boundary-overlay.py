from pathlib import Path
import hashlib, json, struct, sys

p = Path(sys.argv[1])
raw = p.read_bytes()
assert len(raw) == 64 * 1024 * 1024
mbr = raw[:512]
assert mbr[510:512] == bytes((0x55, 0xaa))
part_start, part_count = struct.unpack_from("<II", mbr, 454)
vbr = raw[part_start * 512:(part_start + 1) * 512]
assert vbr[510:512] == bytes((0x55, 0xaa)) and vbr[82:87] == b"FAT32"
spc = vbr[13]
reserved = struct.unpack_from("<H", vbr, 14)[0]
nfats = vbr[16]
fatsz = struct.unpack_from("<I", vbr, 36)[0]
root_cluster = struct.unpack_from("<I", vbr, 44)[0]
fat_offset = (part_start + reserved) * 512
fat = raw[fat_offset:fat_offset + fatsz * 512]
assert fat == raw[fat_offset + fatsz * 512:fat_offset + 2 * fatsz * 512]
data_lba = part_start + reserved + nfats * fatsz
def fat_value(c):
    return struct.unpack_from("<I", fat, c * 4)[0] & 0x0fffffff
def chain(first):
    out = []
    c = first
    while 2 <= c < 0x0ffffff8 and c not in out:
        out.append(c)
        c = fat_value(c)
    assert c >= 0x0ffffff8
    return out
def cluster_bytes(c):
    off = (data_lba + (c - 2) * spc) * 512
    return raw[off:off + spc * 512]
roots = chain(root_cluster)
root_data = b"".join(cluster_bytes(c) for c in roots)
entries = {}
for off in range(0, len(root_data), 32):
    e = root_data[off:off + 32]
    if not e or e[0] == 0:
        break
    if e[0] != 0xe5:
        entries[e[:11]] = (off, e)
expected = {
    b"TLMTEST HC ": ("CEFA460E2B2BBF3A5074E136BFE79717B58C472911C6FFF536F6EBC5160FB297", 10724),
    b"MODEL   TER": ("AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E", 690256),
}
files = []
for alias, (expected_hash, expected_size) in expected.items():
    off, entry = entries[alias]
    size = struct.unpack_from("<I", entry, 28)[0]
    first = (struct.unpack_from("<H", entry, 20)[0] << 16) | struct.unpack_from("<H", entry, 26)[0]
    clusters = chain(first)
    content = b"".join(cluster_bytes(c) for c in clusters)[:size]
    got = hashlib.sha256(content).hexdigest().upper()
    assert size == expected_size and got == expected_hash, (alias, size, got)
    files.append({"alias": alias.decode("ascii"), "directory_offset": off, "size": size, "chain_length": len(clusters), "sha256": got, "readback_exact": True})
print(json.dumps({"fat_mirrors_equal": True, "partition_start_lba": part_start, "partition_sectors": part_count, "root_chain": roots, "files": files}, indent=2))

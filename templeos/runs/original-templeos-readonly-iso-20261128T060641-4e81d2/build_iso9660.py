import argparse, struct

SECTOR = 2048
TOTAL = 22

def both16(n): return struct.pack('<H', n) + struct.pack('>H', n)
def both32(n): return struct.pack('<I', n) + struct.pack('>I', n)
def iso_date(): return bytes((126, 11, 28, 0, 0, 0, 0))
def rec(extent, size, flags, name):
    if isinstance(name, str): name = name.encode('ascii')
    base = bytes((0,)) + struct.pack('<I', extent) + struct.pack('>I', extent)
    base += struct.pack('<I', size) + struct.pack('>I', size) + iso_date()
    base += bytes((flags, 0, 0)) + both16(1) + bytes((len(name),)) + name
    if (len(base) + 1) & 1: base += b'\0'
    return bytes((len(base) + 1,)) + base

def build(src, dst):
    data = open(src, 'rb').read()
    sectors = bytearray(TOTAL * SECTOR)
    pvd = bytearray(SECTOR)
    pvd[0] = 1; pvd[1:6] = b'CD001'; pvd[6] = 1
    pvd[8:40] = b'TERI'.ljust(32, b' ')
    pvd[40:72] = b'TERI_HELLO'.ljust(32, b' ')
    pvd[80:88] = both32(TOTAL)
    pvd[120:124] = both16(1); pvd[124:128] = both16(1); pvd[128:132] = both16(SECTOR)
    pvd[132:140] = both32(9)
    pvd[140:144] = struct.pack('<I', 20); pvd[148:152] = struct.pack('>I', 21)
    root = rec(18, SECTOR, 2, b'\0')
    assert len(root) == 34
    pvd[156:190] = root
    stamp = b'2026112800000000\0'
    for off in (813, 830, 847, 864): pvd[off:off+17] = stamp
    sectors[16*SECTOR:17*SECTOR] = pvd
    term = bytearray(SECTOR); term[0] = 255; term[1:6] = b'CD001'; term[6] = 1
    sectors[17*SECTOR:18*SECTOR] = term
    directory = bytearray(SECTOR)
    entries = [rec(18, SECTOR, 2, b'\0'), rec(18, SECTOR, 2, b'\1'), rec(19, len(data), 0, 'HELLO.HC;1')]
    pos = 0
    for entry in entries: directory[pos:pos+len(entry)] = entry; pos += len(entry)
    sectors[18*SECTOR:19*SECTOR] = directory
    sectors[19*SECTOR:19*SECTOR+len(data)] = data
    # Root path-table entry: identifier 0, parent directory number 1.
    sectors[20*SECTOR:20*SECTOR+9] = bytes((1,0)) + struct.pack('<I',18) + struct.pack('<H',1) + b'\0'
    sectors[21*SECTOR:21*SECTOR+9] = bytes((1,0)) + struct.pack('>I',18) + struct.pack('>H',1) + b'\0'
    open(dst, 'wb').write(sectors)
    # Verify the volume descriptor, file directory record, extent, and payload.
    check = open(dst, 'rb').read()
    assert len(check) == TOTAL*SECTOR and check[16*SECTOR:16*SECTOR+7] == b'\x01CD001\x01'
    assert check[18*SECTOR+101:18*SECTOR+111] == b'HELLO.HC;1'
    extent = struct.unpack('<I', check[18*SECTOR+70:18*SECTOR+74])[0]
    length = struct.unpack('<I', check[18*SECTOR+78:18*SECTOR+82])[0]
    assert extent == 19 and length == len(data) and check[extent*SECTOR:extent*SECTOR+length] == data

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('source'); ap.add_argument('iso'); a = ap.parse_args(); build(a.source, a.iso)




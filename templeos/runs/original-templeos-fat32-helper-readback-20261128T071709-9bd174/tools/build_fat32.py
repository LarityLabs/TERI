from pathlib import Path
import hashlib, math, struct, sys
root=Path(__file__).resolve().parent.parent
source=root/"pinned-source/Kernel/BlkDev/FileSysISO.HC"
image=root/"helper-fat32.raw"
data=source.read_bytes()
sector=512; total=131072; part_start=2048; part_sectors=total-part_start
reserved=32; nfats=2; spc=1
fat_sectors=1
while True:
    clusters=part_sectors-reserved-nfats*fat_sectors
    needed=((clusters+2)*4+sector-1)//sector
    if needed==fat_sectors: break
    fat_sectors=needed
clusters=part_sectors-reserved-nfats*fat_sectors
assert clusters>=65525
file_clusters=(len(data)+sector-1)//sector
assert file_clusters>0 and file_clusters+2<clusters

def u16(b,o,v):struct.pack_into("<H",b,o,v)
def u32(b,o,v):struct.pack_into("<I",b,o,v)
# Write raw image. The only partition is a read-only FAT32 primary partition.
with image.open("wb") as f:f.truncate(total*sector)
# MBR
mbr=bytearray(sector)
struct.pack_into("<I",mbr,440,0x54455249)
mbr[446]=0
mbr[450]=0x0C
mbr[454:458]=struct.pack("<I",part_start)
mbr[458:462]=struct.pack("<I",part_sectors)
mbr[510:512]=b"\x55\xAA"
# FAT32 volume boot record
bpb=bytearray(sector)
bpb[0:3]=b"\xEB\x58\x90"; bpb[3:11]=b"TERIFAT "
u16(bpb,11,sector); bpb[13]=spc; u16(bpb,14,reserved); bpb[16]=nfats
u16(bpb,17,0); u16(bpb,19,0); bpb[21]=0xF8; u16(bpb,22,0)
u16(bpb,24,63); u16(bpb,26,255); u32(bpb,28,part_start); u32(bpb,32,part_sectors)
u32(bpb,36,fat_sectors); u16(bpb,40,0); u16(bpb,42,0); u32(bpb,44,2); u16(bpb,48,1); u16(bpb,50,6)
bpb[64]=0x80; bpb[66]=0x29; u32(bpb,67,0x20261128); bpb[71:82]=b"TERIHELPER "; bpb[82:90]=b"FAT32   "; bpb[510:512]=b"\x55\xAA"
# FAT32 FSInfo sector
fsi=bytearray(sector); u32(fsi,0,0x41615252); u32(fsi,484,0x61417272); u32(fsi,488,clusters-file_clusters-1); u32(fsi,492,4); fsi[510:512]=b"\x55\xAA"
fat=bytearray(fat_sectors*sector)
for cl,val in ((0,0x0FFFFFF8),(1,0x0FFFFFFF),(2,0x0FFFFFFF)):
    u32(fat,cl*4,val)
for i in range(file_clusters):
    cl=3+i; val=(cl+1) if i+1<file_clusters else 0x0FFFFFFF
    u32(fat,cl*4,val)
# Root directory: short-name entry FILESYSI.HC, then end marker.
rootdir=bytearray(sector)
rootdir[0:11]=b"FILESYSIHC "
rootdir[11]=0x20
u16(rootdir,20,0); u16(rootdir,26,3); u32(rootdir,28,len(data))
payload=bytearray(file_clusters*sector); payload[:len(data)]=data
with image.open("r+b") as f:
    f.seek(0); f.write(mbr)
    f.seek(part_start*sector); f.write(bpb)
    f.seek((part_start+1)*sector); f.write(fsi)
    f.seek((part_start+6)*sector); f.write(bpb)
    f.seek((part_start+7)*sector); f.write(fsi)
    fat_start=part_start+reserved
    f.seek(fat_start*sector); f.write(fat)
    f.seek((fat_start+fat_sectors)*sector); f.write(fat)
    data_start=part_start+reserved+nfats*fat_sectors
    f.seek(data_start*sector); f.write(rootdir)
    f.seek((data_start+1)*sector); f.write(payload)
print(f"image={image}\nbytes={image.stat().st_size}\nsectors={total}\npartition_start={part_start}\npartition_sectors={part_sectors}\nfat_sectors={fat_sectors}\ndata_clusters={clusters}\nfile_clusters={file_clusters}\nfile_name=FILESYSI.HC\nfile_bytes={len(data)}\nfile_sha256={hashlib.sha256(data).hexdigest().upper()}\nimage_sha256={hashlib.sha256(image.read_bytes()).hexdigest().upper()}")

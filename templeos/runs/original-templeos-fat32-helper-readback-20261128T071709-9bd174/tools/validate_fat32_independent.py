from pathlib import Path
import hashlib, json, struct
root_path=Path(__file__).resolve().parent.parent
img=(root_path/"helper-fat32.raw").read_bytes()
src=(root_path/"pinned-source/Kernel/BlkDev/FileSysISO.HC").read_bytes()
S=512
assert len(img)==131072*S
assert img[510:512]==b"\x55\xAA"
part=img[446:462]
ptype=part[4]; start=struct.unpack_from("<I",part,8)[0]; count=struct.unpack_from("<I",part,12)[0]
assert ptype==0x0C and start==2048 and count==131072-2048
vol=start*S; bpb=img[vol:vol+S]
assert bpb[510:512]==b"\x55\xAA"
bps=struct.unpack_from("<H",bpb,11)[0]; spc=bpb[13]; reserved=struct.unpack_from("<H",bpb,14)[0]; nf=bpb[16]; fatsz=struct.unpack_from("<I",bpb,36)[0]; root=struct.unpack_from("<I",bpb,44)[0]; total=struct.unpack_from("<I",bpb,32)[0]
assert (bps,spc,reserved,nf,root,total)==(512,1,32,2,2,count)
assert bpb[82:90]==b"FAT32   "
assert img[(start+1)*S:(start+1)*S+4]==b"RRaA"
assert img[(start+6)*S:(start+7)*S]==bpb
fat_start=(start+reserved)*S; fat_bytes=fatsz*S
fat1=img[fat_start:fat_start+fat_bytes]; fat2=img[fat_start+fat_bytes:fat_start+2*fat_bytes]
assert fat1==fat2
clusters=(count-reserved-nf*fatsz)//spc
assert clusters>=65525

def fatent(n):return struct.unpack_from("<I",fat1,n*4)[0]&0x0FFFFFFF
data_start=start+reserved+nf*fatsz
root_off=(data_start+(root-2)*spc)*S
rootdir=img[root_off:root_off+spc*S]
entry=None
for off in range(0,len(rootdir),32):
 e=rootdir[off:off+32]
 if not e[0]:break
 if e[:11]==b"FILESYSIHC ":entry=e;break
assert entry is not None and entry[11]==0x20
size=struct.unpack_from("<I",entry,28)[0]
first=(struct.unpack_from("<H",entry,20)[0]<<16)|struct.unpack_from("<H",entry,26)[0]
assert size==len(src) and first==3
chain=[]; cur=first
while cur<0x0FFFFFF8:
 assert cur>=2 and cur<clusters+2 and cur not in chain
 chain.append(cur); cur=fatent(cur)
assert cur>=0x0FFFFFF8
chunks=[]
for cl in chain:
 off=(data_start+(cl-2)*spc)*S
 chunks.append(img[off:off+spc*S])
contents=b"".join(chunks)[:size]
assert contents==src
assert hashlib.sha256(contents).digest()==hashlib.sha256(src).digest()
report={"image_bytes":len(img),"image_sha256":hashlib.sha256(img).hexdigest().upper(),"mbr_partition_type":hex(ptype),"partition_start_lba":start,"partition_sectors":count,"fat32_cluster_count":clusters,"fat_sectors":fatsz,"fat_copies_equal":True,"file_short_name":"FILESYSI.HC","file_size":size,"file_sha256":hashlib.sha256(contents).hexdigest().upper(),"payload_matches_pinned_source":True,"file_cluster_chain":chain}
(root_path/"fat32-independent-validation.json").write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(report,indent=2))


from pathlib import Path
import struct,sys
p=Path(sys.argv[1]); f=p.open('rb')
mbr=f.read(512);part=mbr[446:462]
start=struct.unpack_from('<I',part,8)[0];nsec=struct.unpack_from('<I',part,12)[0]
f.seek(start*512);bpb=f.read(512)
spc=bpb[13];reserved=struct.unpack_from('<H',bpb,14)[0];nfats=bpb[16];fatsz=struct.unpack_from('<I',bpb,36)[0];root=struct.unpack_from('<I',bpb,44)[0]
data_start=start+reserved+nfats*fatsz
print('partition_start',start,'partition_sectors',nsec,'spc',spc,'reserved',reserved,'nfats',nfats,'fat_sectors',fatsz,'root_cluster',root,'data_start',data_start)
fat_start=start+reserved
f.seek(fat_start*512);fat=f.read(fatsz*512)
chain=[];c=root
while 2<=c<0x0ffffff8 and c not in chain:
 chain.append(c); c=struct.unpack_from('<I',fat,c*4)[0]&0x0fffffff
print('root_chain',chain)
rootbytes=bytearray()
for cl in chain:
 f.seek((data_start+(cl-2)*spc)*512);rootbytes.extend(f.read(spc*512))
for off in range(0,len(rootbytes),32):
 e=rootbytes[off:off+32]
 if not e or e[0]==0:break
 if e[0]==0xe5 or e[11]==0x0f:continue
 name=e[:11].decode('ascii','replace');cl=(struct.unpack_from('<H',e,20)[0]<<16)|struct.unpack_from('<H',e,26)[0];size=struct.unpack_from('<I',e,28)[0]
 print('entry',off,name,'cluster',cl,'size',size,'attr',hex(e[11]))



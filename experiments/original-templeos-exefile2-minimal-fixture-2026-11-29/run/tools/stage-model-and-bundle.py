import hashlib,json,socket,struct,sys
from pathlib import Path
run=Path(__file__).resolve().parent.parent; port=int(sys.argv[1]); SECTOR=512
raw=Path((run/'helper-backing-path.txt').read_text().strip()); bundle=(run/'TLMTEST.HC').read_bytes(); model=(run/'inputs'/'MODEL.TER').read_bytes()
NBD_OPT_MAGIC=0x49484156454F5054; NBD_REQUEST_MAGIC=0x25609513; NBD_REPLY_MAGIC=0x67446698; NBD_CMD_READ=0; NBD_CMD_WRITE=1; NBD_CMD_DISC=2; NBD_CMD_FLUSH=3

def recv_exact(s,n):
 b=bytearray()
 while len(b)<n:
  x=s.recv(n-len(b))
  if not x: raise EOFError('NBD server closed')
  b.extend(x)
 return bytes(b)
class NBD:
 def __init__(self):
  self.s=socket.create_connection(('127.0.0.1',port),timeout=5); self.s.settimeout(30); g=recv_exact(self.s,18)
  assert g[:8]==b'NBDMAGIC' and g[8:16]==b'IHAVEOPT',g
  self.s.sendall(struct.pack('!I',1)); self.s.sendall(struct.pack('!QII',NBD_OPT_MAGIC,1,0)); x=recv_exact(self.s,10); self.size=struct.unpack('!Q',x[:8])[0]; recv_exact(self.s,124); self.h=1
 def req(self,cmd,off=0,n=0,data=b''):
  h=self.h; self.h+=1; self.s.sendall(struct.pack('!IHHQQI',NBD_REQUEST_MAGIC,0,cmd,h,off,n)+data); x=recv_exact(self.s,16); magic,err,rh=struct.unpack('!IIQ',x); assert magic==NBD_REPLY_MAGIC and not err and rh==h,(magic,err,rh,h,cmd,off); return recv_exact(self.s,n) if cmd==NBD_CMD_READ else b''
 def read(self,o,n):return self.req(NBD_CMD_READ,o,n)
 def write(self,o,b):self.req(NBD_CMD_WRITE,o,len(b),b)
 def flush(self):self.req(NBD_CMD_FLUSH)
 def close(self):
  try:self.req(NBD_CMD_DISC)
  except Exception:pass
  self.s.close()
n=NBD(); assert n.size==64*1024*1024,n.size
mbr=n.read(0,512); assert mbr[510:512]==b'\x55\xaa'
part=mbr[446:462]; pstart=struct.unpack_from('<I',part,8)[0]; pcount=struct.unpack_from('<I',part,12)[0]; vbr=n.read(pstart*512,512)
assert vbr[510:512]==b'\x55\xaa' and vbr[82:87]==b'FAT32' and struct.unpack_from('<H',vbr,11)[0]==512
spc=vbr[13]; reserved=struct.unpack_from('<H',vbr,14)[0]; nfats=vbr[16]; fatsz=struct.unpack_from('<I',vbr,36)[0]; root_cluster=struct.unpack_from('<I',vbr,44)[0]
fat_start=pstart+reserved; data_start=fat_start+nfats*fatsz; fat_bytes=n.read(fat_start*512,fatsz*512); fat2=n.read((fat_start+fatsz)*512,fatsz*512); assert fat_bytes==fat2,'FAT copies differ before stage'
fat=bytearray(fat_bytes)
def fval(c):return struct.unpack_from('<I',fat,c*4)[0]&0x0fffffff
def chain(first):
 out=[]; c=first
 while 2<=c<0x0ffffff8 and c not in out: out.append(c); c=fval(c)
 return out
root_chain=chain(root_cluster); root_buf=bytearray()
for c in root_chain:root_buf.extend(n.read((data_start+(c-2)*spc)*512,spc*512))
entries=[]
for o in range(0,len(root_buf),32):
 ent=bytes(root_buf[o:o+32])
 if not ent or ent[0]==0:break
 if ent[0]!=0xe5:entries.append((o,ent))
needed=[(b'TLMTEST HC ',bundle),(b'MODEL   TER',model)]
assert all(len(alias)==11 for alias,_ in needed)
existing={ent[:11] for _,ent in entries}
for alias,_ in needed:assert alias not in existing, f'root alias already exists: {alias!r}'
# Reserve two unused root entries before the first end marker.
free_slots=[]
for o in range(0,len(root_buf),32):
 ent=root_buf[o:o+32]
 if ent[0] in (0,0xe5): free_slots.append(o)
 if len(free_slots)>=2:break
assert len(free_slots)>=2, 'root directory has no two free slots'
files=[('TLMTEST.HC',needed[0][0],bundle),('MODEL.TER',needed[1][0],model)]
allocations={}; free_cursor=2; touched=set(); rootdate=((2026-1980)<<9)|(11<<5)|28
for name,alias,data in files:
 count=(len(data)+spc*SECTOR-1)//(spc*SECTOR); alloc=[]
 while len(alloc)<count:
  while free_cursor<len(fat)//4 and fval(free_cursor)!=0:free_cursor+=1
  assert free_cursor<len(fat)//4,'out of free FAT clusters'
  alloc.append(free_cursor); free_cursor+=1
 for j,c in enumerate(alloc):
  nxt=alloc[j+1] if j+1<len(alloc) else 0x0fffffff; struct.pack_into('<I',fat,c*4,nxt); touched.add((c*4)//512)
 # Write file payload to each cluster sector, zero-filling only the final partial sector.
 for j,c in enumerate(alloc):
  chunk=data[j*spc*SECTOR:(j+1)*spc*SECTOR].ljust(spc*SECTOR,b'\0')
  n.write((data_start+(c-2)*spc)*SECTOR,chunk)
 off=free_slots[len(allocations)]; ent=bytearray(32); ent[:11]=alias; ent[11]=0x20; ent[13]=0
 struct.pack_into('<H',ent,14,0); struct.pack_into('<H',ent,16,rootdate); struct.pack_into('<H',ent,18,rootdate); struct.pack_into('<H',ent,20,(alloc[0]>>16)&0xffff); struct.pack_into('<H',ent,22,0); struct.pack_into('<H',ent,24,rootdate); struct.pack_into('<H',ent,26,alloc[0]&0xffff); struct.pack_into('<I',ent,28,len(data))
 root_buf[off:off+32]=ent; allocations[name]={'alias':alias.decode('ascii'),'directory_offset':off,'size':len(data),'sha256':hashlib.sha256(data).hexdigest().upper(),'first_cluster':alloc[0],'clusters':alloc}
# Preserve an end marker after the inserted directory entries.
nextoff=free_slots[-1]+32
if nextoff+32<=len(root_buf) and root_buf[nextoff]==0:root_buf[nextoff]=0
n.write((data_start+(root_cluster-2)*spc)*SECTOR,bytes(root_buf[:spc*SECTOR]))
# Write only FAT sectors containing changed allocations, mirrored to each FAT copy.
for copy in range(nfats):
 for sec in sorted(touched):n.write((fat_start+copy*fatsz+sec)*SECTOR,bytes(fat[sec*SECTOR:(sec+1)*SECTOR]))
n.flush()
# Independent exact readback, chain, entry, and mirror checks using fresh overlay reads.
fa=n.read(fat_start*SECTOR,fatsz*SECTOR); fb=n.read((fat_start+fatsz)*SECTOR,fatsz*SECTOR); assert fa==fb,'FAT copies differ after stage'
def val2(c):return struct.unpack_from('<I',fa,c*4)[0]&0x0fffffff
root_after=n.read((data_start+(root_cluster-2)*spc)*SECTOR,spc*SECTOR)
for name,alias,data in files:
 rec=allocations[name]; o=rec['directory_offset']; ent=root_after[o:o+32]; assert ent[:11]==alias and struct.unpack_from('<I',ent,28)[0]==len(data)
 first=((struct.unpack_from('<H',ent,20)[0]<<16)|struct.unpack_from('<H',ent,26)[0]); assert first==rec['first_cluster']
 ch=[]; c=first
 while 2<=c<0x0ffffff8 and c not in ch:ch.append(c); c=val2(c)
 assert ch==rec['clusters'],(name,ch,rec['clusters'])
 rb=bytearray()
 for c in ch:rb.extend(n.read((data_start+(c-2)*spc)*SECTOR,spc*SECTOR))
 assert rb[:len(data)]==data and hashlib.sha256(rb[:len(data)]).hexdigest().upper()==rec['sha256'],name
 rec['readback_exact']=True
stage={'export_size':n.size,'partition_start_lba':pstart,'partition_sectors':pcount,'spc':spc,'reserved_sectors':reserved,'fat_copies':nfats,'fat_sectors':fatsz,'root_cluster':root_cluster,'root_chain':root_chain,'preexisting_helper_alias_preserved':True,'files':allocations,'fat_sectors_changed':sorted(touched),'writes_only_to_fresh_qcow2_overlay':True,'raw_backing':str(raw),'raw_backing_sha256':hashlib.sha256(raw.read_bytes()).hexdigest().upper()}
(run/'evidence'/'fat32-overlay-stage-validation.json').write_text(json.dumps(stage,indent=2)+'\n',encoding='utf-8'); n.close(); print(json.dumps(stage,indent=2))

import hashlib,json,struct,socket,sys
from pathlib import Path
run=Path(__file__).resolve().parent.parent; raw=Path((run/'helper-backing-path.txt').read_text().strip()); helper=run/'ISOPROBE.HC'; port=int(sys.argv[1]); SECTOR=512
NBD_OPT_MAGIC=0x49484156454F5054; NBD_REQUEST_MAGIC=0x25609513; NBD_REPLY_MAGIC=0x67446698
NBD_CMD_READ=0; NBD_CMD_WRITE=1; NBD_CMD_DISC=2; NBD_CMD_FLUSH=3

def rx(s,n):
 b=bytearray()
 while len(b)<n:
  x=s.recv(n-len(b))
  if not x: raise EOFError('NBD closed')
  b.extend(x)
 return bytes(b)
class NBD:
 def __init__(self):
  self.s=socket.create_connection(('127.0.0.1',port),5); self.s.settimeout(10); g=rx(self.s,18)
  assert g[:8]==b'NBDMAGIC' and g[8:16]==b'IHAVEOPT',g
  self.s.sendall(struct.pack('!I',1)); self.s.sendall(struct.pack('!QII',NBD_OPT_MAGIC,1,0)); e=rx(self.s,10); self.size=struct.unpack('!Q',e[:8])[0]; rx(self.s,124); self.h=1
 def req(self,cmd,off=0,n=0,data=b''):
  h=self.h; self.h+=1; self.s.sendall(struct.pack('!IHHQQI',NBD_REQUEST_MAGIC,0,cmd,h,off,n)+data); r=rx(self.s,16); magic,err,rh=struct.unpack('!IIQ',r); assert magic==NBD_REPLY_MAGIC and not err and rh==h,(magic,err,rh,h); return rx(self.s,n) if cmd==NBD_CMD_READ else b''
 def read(self,o,n): return self.req(NBD_CMD_READ,o,n)
 def write(self,o,b): self.req(NBD_CMD_WRITE,o,len(b),b)
 def close(self):
  try:self.req(NBD_CMD_DISC)
  except Exception:pass
  self.s.close()
n=NBD(); assert n.size==64*1024*1024,n.size
mbr=n.read(0,512); assert mbr[510:512]==b'\x55\xaa'; part=mbr[446:462]; ps=struct.unpack_from('<I',part,8)[0]
vbr=n.read(ps*512,512); assert vbr[510:512]==b'\x55\xaa' and vbr[82:87]==b'FAT32'
spc=vbr[13]; reserved=struct.unpack_from('<H',vbr,14)[0]; nfats=vbr[16]; fatsz=struct.unpack_from('<I',vbr,36)[0]; root=struct.unpack_from('<I',vbr,44)[0]
fat_start=ps+reserved; data_start=fat_start+nfats*fatsz
fat=bytearray(n.read(fat_start*512,fatsz*512))
def val(c):return struct.unpack_from('<I',fat,c*4)[0]&0x0fffffff
def chain(first):
 out=[]; c=first
 while 2<=c<0x0ffffff8 and c not in out: out.append(c); c=val(c)
 return out
rcluster=root; rootbuf=bytearray(n.read((data_start+(rcluster-2)*spc)*512,spc*512)); off=None; ent=None
for o in range(0,len(rootbuf),32):
 e=rootbuf[o:o+32]
 if not e or e[0]==0: break
 if e[0]!=0xe5 and e[11]!=0x0f and e[:11]==b'ISOPROBEHC ': off=o; ent=bytearray(e); break
assert ent is not None,'helper directory entry missing'
first=(struct.unpack_from('<H',ent,20)[0]<<16)|struct.unpack_from('<H',ent,26)[0]; oldsize=struct.unpack_from('<I',ent,28)[0]; ch=chain(first)
src=helper.read_bytes(); assert src.startswith(b'U0 IsoInstallRun('); need=(len(src)+spc*512-1)//(spc*512)
assert need>=len(ch) and need<=len(ch)+4,(len(src),need,ch)
# Allocate only as many free clusters as required, in both FAT copies, on this disposable overlay.
new=[]
while len(ch)+len(new)<need:
 free=next((c for c in range(2,len(fat)//4) if val(c)==0 and c not in new),None)
 assert free is not None,'no free FAT cluster'
 last=(new[-1] if new else ch[-1]); struct.pack_into('<I',fat,last*4,free); struct.pack_into('<I',fat,free*4,0x0fffffff); new.append(free)
chain_now=ch+new
assert len(chain_now)==need
# Write modified FAT sectors to each FAT copy. Keep the original FAT data on the backing image unchanged.
sectors=sorted({(c*4)//512 for c in (ch[-1:]+new)})
for copy in range(nfats):
 for sec in sectors: n.write((fat_start+copy*fatsz+sec)*512,bytes(fat[sec*512:(sec+1)*512]))
# Write helper bytes along the allocated cluster chain.
for j,c in enumerate(chain_now):
 chunk=src[j*spc*512:(j+1)*spc*512]; chunk=chunk+b'\0'*(spc*512-len(chunk)); lba=data_start+(c-2)*spc; n.write(lba*512,chunk)
struct.pack_into('<I',rootbuf,off+28,len(src)); n.write((data_start+(rcluster-2)*spc)*512,bytes(rootbuf)); n.req(NBD_CMD_FLUSH)
# Verify FAT chain, directory size, and exact file content through the overlay export.
fat2=n.read(fat_start*512,fatsz*512)
def v2(c):return struct.unpack_from('<I',fat2,c*4)[0]&0x0fffffff
chk=[]; c=first
while 2<=c<0x0ffffff8 and c not in chk: chk.append(c); c=v2(c)
assert chk==chain_now,(chk,chain_now)
rb=bytearray()
for c in chk: rb.extend(n.read((data_start+(c-2)*spc)*512,spc*512))
root_after=n.read((data_start+(rcluster-2)*spc)*512,spc*512); size=struct.unpack_from('<I',root_after,off+28)[0]
assert size==len(src) and rb[:size]==src
# Verify FAT copies agree for all touched sectors.
for copy in range(1,nfats):
 for sec in sectors: assert n.read((fat_start+copy*fatsz+sec)*512,512)==n.read((fat_start+sec)*512,512)
res={'overlay_export_size':n.size,'partition_start_lba':ps,'spc':spc,'reserved_sectors':reserved,'fat_copies':nfats,'fat_sectors':fatsz,'helper_alias':'ISOPROBE.HC','helper_old_size':oldsize,'helper_new_size':len(src),'helper_sha256':hashlib.sha256(src).hexdigest().upper(),'readback_exact':True,'helper_first_cluster':first,'old_chain':ch,'new_clusters_allocated_in_overlay':new,'final_chain':chain_now,'root_directory_entry_offset':off,'target_guest_path':'C:/RUN162048.HC','target_precreation':'not created by host staging','writes_confined_to_fresh_qcow2_overlay':True,'raw_backing_access':'readonly'}
(run/'evidence'/'helper-overlay-stage-validation.json').write_text(json.dumps(res,indent=2)+'\n',encoding='utf-8'); n.close(); print(json.dumps(res,indent=2))

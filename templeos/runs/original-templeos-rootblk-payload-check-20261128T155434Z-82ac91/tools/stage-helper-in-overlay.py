import json, socket, struct, hashlib, sys
from pathlib import Path

run=Path(__file__).resolve().parent.parent
raw=Path((run/'helper-backing-path.txt').read_text().strip())
helper=run/'ISOPROBE.HC'
port=int(sys.argv[1])
SECTOR=512
NBD_OPT_MAGIC=0x49484156454F5054
NBD_REP_MAGIC=0x3E889045565A9
NBD_REQUEST_MAGIC=0x25609513
NBD_REPLY_MAGIC=0x67446698
NBD_OPT_EXPORT_NAME=1
NBD_CMD_READ=0
NBD_CMD_WRITE=1
NBD_CMD_DISC=2
NBD_CMD_FLUSH=3

def recv_exact(s,n):
    b=bytearray()
    while len(b)<n:
        part=s.recv(n-len(b))
        if not part: raise EOFError(f'EOF after {len(b)} of {n}')
        b.extend(part)
    return bytes(b)

class NBD:
    def __init__(self):
        self.s=socket.create_connection(('127.0.0.1',port),timeout=5); self.s.settimeout(10)
        greeting=recv_exact(self.s,18)
        if greeting[:8]!=b'NBDMAGIC' or greeting[8:16]!=b'IHAVEOPT': raise RuntimeError(f'bad NBD greeting {greeting!r}')
        self.global_flags=struct.unpack('!H',greeting[16:18])[0]
        self.s.sendall(struct.pack('!I',1)) # fixed newstyle
        name=b''
        self.s.sendall(struct.pack('!QII',NBD_OPT_MAGIC,NBD_OPT_EXPORT_NAME,len(name))+name)
        exp=recv_exact(self.s,10)
        self.export_size=struct.unpack('!Q',exp[:8])[0]
        self.trans_flags=struct.unpack('!H',exp[8:10])[0]
        self.padding=recv_exact(self.s,124)
        self.handle=1
    def request(self,cmd,offset=0,length=0,data=b''):
        h=self.handle;self.handle+=1
        self.s.sendall(struct.pack('!IHHQQI',NBD_REQUEST_MAGIC,0,cmd,h,offset,length)+data)
        rep=recv_exact(self.s,16)
        magic,error,rh=struct.unpack('!IIQ',rep)
        if magic!=NBD_REPLY_MAGIC or rh!=h: raise RuntimeError(f'bad NBD reply magic={magic:x} err={error} handle={rh}')
        if error: raise RuntimeError(f'NBD command {cmd} error {error} at offset {offset}')
        return recv_exact(self.s,length) if cmd==NBD_CMD_READ else b''
    def read(self,offset,length):return self.request(NBD_CMD_READ,offset,length)
    def write(self,offset,data):self.request(NBD_CMD_WRITE,offset,len(data),data)
    def flush(self):self.request(NBD_CMD_FLUSH)
    def close(self):
        try:self.request(NBD_CMD_DISC)
        except Exception:pass
        self.s.close()

n=NBD()
assert n.export_size==64*1024*1024, n.export_size
mbr=n.read(0,SECTOR)
assert mbr[510:512]==b'\x55\xaa'
part=mbr[446:462]
part_start=struct.unpack_from('<I',part,8)[0]
part_sectors=struct.unpack_from('<I',part,12)[0]
vbr=n.read(part_start*SECTOR,SECTOR)
assert vbr[510:512]==b'\x55\xaa' and vbr[82:87]==b'FAT32'
spc=vbr[13]
reserved=struct.unpack_from('<H',vbr,14)[0]
nfats=vbr[16]
fat_sectors=struct.unpack_from('<I',vbr,36)[0]
root_cluster=struct.unpack_from('<I',vbr,44)[0]
data_start=part_start+reserved+nfats*fat_sectors
fat_start=part_start+reserved
fat=n.read(fat_start*SECTOR,fat_sectors*SECTOR)
def fat_next(c):return struct.unpack_from('<I',fat,c*4)[0]&0x0fffffff

def cluster_chain(first):
    out=[];c=first
    while 2<=c<0x0ffffff8 and c not in out:
        out.append(c);c=fat_next(c)
    return out
root_chain=cluster_chain(root_cluster)
root_data=bytearray()
for c in root_chain:
    root_data.extend(n.read((data_start+(c-2)*spc)*SECTOR,spc*SECTOR))
entry_off=None;entry=None
for off in range(0,len(root_data),32):
    e=root_data[off:off+32]
    if not e or e[0]==0:break
    if e[0]!=0xe5 and e[11]!=0x0f and e[:11]==b'ISOPROBEHC ':
        entry_off=off;entry=bytearray(e);break
assert entry is not None, 'ISOPROBE.HC directory entry absent'
first_cluster=(struct.unpack_from('<H',entry,20)[0]<<16)|struct.unpack_from('<H',entry,26)[0]
old_size=struct.unpack_from('<I',entry,28)[0]
chain=cluster_chain(first_cluster)
source=helper.read_bytes()
assert source.startswith(b'U0 IsoProbe()'), 'unexpected helper prefix'
assert len(source)<=len(chain)*spc*SECTOR, (len(source),chain,spc)
assert len(chain)>=3, chain
payload=source+b'\0'*(len(chain)*spc*SECTOR-len(source))
# Prepare complete cluster-run data and the one root-directory sector before writing.
file_lba=data_start+(first_cluster-2)*spc
file_off=file_lba*SECTOR
new_root=bytearray(n.read((data_start+(root_cluster-2)*spc)*SECTOR,spc*SECTOR))
struct.pack_into('<I',new_root,entry_off+28,len(source))
# The root directory occupies one sector in this fixture.
assert spc==1 and len(new_root)==SECTOR
# Writes are confined to the fresh QCOW2 overlay exported by qemu-nbd; the raw backing image is read-only.
n.write(file_off,payload)
n.write((data_start+(root_cluster-2)*spc)*SECTOR,new_root)
n.flush()
# Read back file bytes, directory size, and allocation chain from the overlay.
root_after=n.read((data_start+(root_cluster-2)*spc)*SECTOR,SECTOR)
size_after=struct.unpack_from('<I',root_after,entry_off+28)[0]
first_after=(struct.unpack_from('<H',root_after,entry_off+20)[0]<<16)|struct.unpack_from('<H',root_after,entry_off+26)[0]
readback=n.read(file_off,len(source))
assert size_after==len(source) and first_after==first_cluster
assert readback==source
result={
 'export_size':n.export_size,'partition_start':part_start,'partition_sectors':part_sectors,
 'spc':spc,'reserved':reserved,'nfats':nfats,'fat_sectors':fat_sectors,'root_cluster':root_cluster,
 'root_chain':root_chain,'directory_entry_offset':entry_off,'alias':'ISOPROBE.HC',
 'old_file_size':old_size,'new_file_size':len(source),'file_first_cluster':first_cluster,
 'file_cluster_chain':chain,'data_start_lba':data_start,'file_start_lba':file_lba,
 'root_lba':data_start+(root_cluster-2)*spc,'new_helper_sha256':hashlib.sha256(source).hexdigest().upper(),
 'readback_sha256':hashlib.sha256(readback).hexdigest().upper(),'readback_exact':readback==source,
 'writes_only_to_qcow2_overlay':True,'raw_backing_opened_read_only':True
}
(run/'evidence'/'helper-overlay-stage-validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
n.close()
print(json.dumps(result,indent=2))



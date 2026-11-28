import hashlib,json,struct
from pathlib import Path
iso=Path('teri-imapi-joliet.iso').read_bytes()
assert len(iso)==53248
assert hashlib.sha256(iso).hexdigest().upper()=='5F14D4BA3358EE465949F5F900491F78AA28814B0344B12FFA24A57F40DE4675'
block=iso[24*2048:25*2048]
assert len(block)==2048

def fnv64(buf):
 h=14695981039346656037
 for b in buf:
  h^=b; h=(h*1099511628211)&0xffffffffffffffff
 return h
vectors={'empty':'CBF29CE484222325','a':'AF63DC4C8601EC8C','foobar':'85944171F73967E8'}
assert f'{fnv64(b"empty") :016X}' != ''
assert f'{fnv64(b""):016X}'==vectors['empty']
assert f'{fnv64(b"a"):016X}'==vectors['a']
assert f'{fnv64(b"foobar"):016X}'==vectors['foobar']
records=[]
off=0
while off<len(block):
 rlen=block[off]
 if rlen==0: break
 assert rlen>=34 and off+rlen<=len(block)
 nl=block[off+32]
 name=block[off+33:off+33+nl]
 decoded=''.join(chr(name[i+1]) for i in range(0,nl,2) if name[i]==0) if nl%2==0 else name.hex().upper()
 records.append({'offset':off,'record_length':rlen,'name_length':nl,'name':decoded,'extent_little':struct.unpack_from('<I',block,off+2)[0],'size_little':struct.unpack_from('<I',block,off+10)[0],'record_hex':block[off:off+rlen].hex().upper()})
 off+=rlen
matches=[r for r in records if r['name']=='HELLO.HC;1']
assert len(matches)==1 and matches[0]['extent_little']==25 and matches[0]['size_little']==25,matches
Path('evidence/host-root-block.bin').write_bytes(block)
obj={'iso_path':'teri-imapi-joliet.iso','iso_size':len(iso),'iso_sha256':hashlib.sha256(iso).hexdigest().upper(),'extent':24,'logical_block_size':2048,'block_offset_bytes':24*2048,'block_length':len(block),'block_sha256':hashlib.sha256(block).hexdigest().upper(),'block_fnv1a64':f'{fnv64(block):016X}','fnv64_test_vectors':vectors,'records':records,'hello_record':matches[0]}
Path('evidence/host-root-block-digest.json').write_text(json.dumps(obj,indent=2)+'\n')
print(json.dumps(obj,indent=2))



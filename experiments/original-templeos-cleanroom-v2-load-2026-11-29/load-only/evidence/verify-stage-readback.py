from pathlib import Path
import hashlib,json,struct,sys
p=Path(sys.argv[1]); b=p.read_bytes(); assert len(b)==64*1024*1024
mbr=b[:512]; assert mbr[510:512]==b'\x55\xaa'; part=mbr[446:462]; start,count=struct.unpack_from('<II',part,8)
vbr=b[start*512:(start+1)*512]; assert vbr[510:512]==b'\x55\xaa' and vbr[82:87]==b'FAT32'
spc=vbr[13]; reserved=struct.unpack_from('<H',vbr,14)[0]; nf= vbr[16]; fatsz=struct.unpack_from('<I',vbr,36)[0]; root=struct.unpack_from('<I',vbr,44)[0]; fat_off=(start+reserved)*512; fat=b[fat_off:fat_off+fatsz*512]; fat2=b[fat_off+fatsz*512:fat_off+2*fatsz*512]; assert fat==fat2
cluster_bytes=spc*512; data_lba=start+reserved+nf*fatsz
def fval(c):return struct.unpack_from('<I',fat,c*4)[0]&0x0fffffff
def chain(first):
 out=[]; c=first
 while 2<=c<0x0ffffff8 and c not in out: out.append(c); c=fval(c)
 assert c>=0x0ffffff8
 return out
def read_cluster(c):
 off=(data_lba+(c-2)*spc)*512; return b[off:off+cluster_bytes]
root_ch=chain(root); rb=b''.join(read_cluster(c) for c in root_ch); entries={}
for o in range(0,len(rb),32):
 e=rb[o:o+32]
 if not e or e[0]==0:break
 if e[0]!=0xe5: entries[e[:11]]= (o,e)
expected={b'TLMTEST HC ':('CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E',10691),b'MODEL   TER':('AAE147455EBA1B321ABE880A0527E682FFDB44E92B84BCCC55171155E39C7D5E',690256)}
out=[]
for alias,(sha,size) in expected.items():
 assert alias in entries,alias
 o,e=entries[alias]; n=struct.unpack_from('<I',e,28)[0]; first=(struct.unpack_from('<H',e,20)[0]<<16)|struct.unpack_from('<H',e,26)[0]; assert n==size
 ch=chain(first); payload=b''.join(read_cluster(c) for c in ch)[:n]; got=hashlib.sha256(payload).hexdigest().upper(); assert got==sha,(alias,got,sha)
 out.append({'alias':alias.decode('ascii'),'directory_offset':o,'size':n,'first_cluster':first,'chain_length':len(ch),'chain_end':fval(ch[-1]),'sha256':got,'readback_exact':True})
print(json.dumps({'source_raw':str(p),'fat_mirrors_equal':True,'root_cluster_chain':root_ch,'files':out},indent=2))

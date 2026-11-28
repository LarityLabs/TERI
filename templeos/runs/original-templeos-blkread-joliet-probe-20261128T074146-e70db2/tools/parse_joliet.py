from pathlib import Path
import json, hashlib, struct
run=Path(__file__).resolve().parent.parent
iso=run/'teri-imapi-joliet.iso'
b=iso.read_bytes(); sector=2048
svd=None; desc=[]
for n in range(16, len(b)//sector):
    x=b[n*sector:(n+1)*sector]
    typ=x[0]; ident=x[1:6]; ver=x[6]
    desc.append({'sector':n,'type':typ,'id':ident.decode('ascii','replace'),'version':ver,'escape':x[88:91].hex().upper()})
    if typ==255: break
    if typ==2 and ident==b'CD001' and ver==1 and x[88:90] in (b'%/',):
        svd={'sector':n,'escape':x[88:91].hex().upper(),'raw':x}
if not svd: raise SystemExit('No Joliet SVD found')
x=svd['raw']; rr=x[156:190]
if rr[0]!=34 or rr[32]!=1 or rr[33]!=0: raise SystemExit(f'unexpected root record {rr.hex()}')
root_extent=struct.unpack_from('<I',rr,2)[0]; root_size=struct.unpack_from('<I',rr,10)[0]
root=b[root_extent*sector:root_extent*sector+root_size]
records=[]; target=None; off=0
while off<len(root):
    ln=root[off]
    if ln==0:
        off=((off//sector)+1)*sector
        continue
    rec=root[off:off+ln]
    if len(rec)<34 or len(rec)!=ln: raise SystemExit(f'bad directory record at {off}, len {ln}, got {len(rec)}')
    nl=rec[32]; name=rec[33:33+nl]
    if nl==1 and name[0] in (0,1): decoded='.' if name[0]==0 else '..'
    else:
        if nl%2: raise SystemExit(f'odd Joliet name length at {off}: {nl}')
        units=[name[i:i+2] for i in range(0,nl,2)]
        decoded=''.join(chr(int.from_bytes(u,'big')) for u in units)
    item={'offset':off,'record_len':ln,'extent_le':struct.unpack_from('<I',rec,2)[0],'extent_be':struct.unpack_from('>I',rec,6)[0],'size_le':struct.unpack_from('<I',rec,10)[0],'size_be':struct.unpack_from('>I',rec,14)[0],'flags':rec[25],'name_len':nl,'name_bytes':name.hex().upper(),'decoded':decoded}
    records.append(item)
    if decoded.upper().split(';')[0]=='HELLO.HC': target=item
    off+=ln
if target is None: raise SystemExit('HELLO.HC not found')
file_bytes=b[target['extent_le']*sector:target['extent_le']*sector+target['size_le']]
fnv=0xcbf29ce484222325
for c in file_bytes: fnv=((fnv^c)*0x100000001b3)&0xffffffffffffffff
expected=b'Print("Hello, World!");\r\n'
if file_bytes!=expected: raise SystemExit(f'payload mismatch: {file_bytes!r}')
result={'iso':str(iso),'iso_size':len(b),'iso_sha256':hashlib.sha256(b).hexdigest().upper(),'descriptors':desc,'joliet_svd_sector':svd['sector'],'escape':svd['escape'],'root_extent_2048':root_extent,'root_size_bytes':root_size,'root_record_hex':rr.hex().upper(),'root_records':records,'hello_record':target,'hello_payload_hex':file_bytes.hex().upper(),'hello_payload_repr':repr(file_bytes),'hello_size':len(file_bytes),'hello_sha256':hashlib.sha256(file_bytes).hexdigest().upper(),'hello_fnv1a64':f'{fnv:016X}'}
(run/'evidence'/'host-joliet-parse.json').write_text(json.dumps(result,indent=2)+'\n')
(run/'evidence'/'host-joliet-parse.txt').write_text(f"SVD sector={svd['sector']} escape={svd['escape']}\nroot extent={root_extent} (2048-byte blocks), size={root_size}\nHELLO record={target}\npayload={file_bytes!r}\nsize={len(file_bytes)} sha256={result['hello_sha256']} fnv1a64={result['hello_fnv1a64']}\n")
print((run/'evidence'/'host-joliet-parse.txt').read_text())

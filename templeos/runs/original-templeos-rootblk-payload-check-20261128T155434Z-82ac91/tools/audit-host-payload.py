import hashlib,json
from pathlib import Path
run=Path(__file__).resolve().parent.parent
iso=run/'teri-imapi-joliet.iso'
source=Path(r'D:\TERI\templeos\runs\original-templeos-blkread-joliet-probe-20261128T074146-e70db2\HELLO.HC')
image=iso.read_bytes()
payload=image[25*2048:25*2048+25]
expected=source.read_bytes()
result={
 'scope':'host-only image/source comparison; no guest payload read',
 'iso_sha256':hashlib.sha256(image).hexdigest().upper(),
 'extent':25,
 'payload_offset_bytes':25*2048,
 'payload_size':len(payload),
 'payload_sha256':hashlib.sha256(payload).hexdigest().upper(),
 'source_path':str(source),
 'source_size':len(expected),
 'source_sha256':hashlib.sha256(expected).hexdigest().upper(),
 'bytes_equal':payload==expected
}
assert result['payload_size']==25 and result['bytes_equal'] and result['source_sha256']=='19DE815AD440C4521E7016127415BA6E248EA0726B9C4352D0A9895603163796'
(run/'evidence'/'host-payload-match.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))


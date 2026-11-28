from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent.parent
iso=json.loads((r/'evidence/host-joliet-parse.json').read_text())
p={'run':str(r),'host_parse_passed':True,'root_extent_2048':iso['root_extent_2048'],'root_size_bytes':iso['root_size_bytes'],'hello_extent_2048':iso['hello_record']['extent_le'],'hello_size':iso['hello_size'],'hello_sha256':iso['hello_sha256'],'hello_fnv1a64':iso['hello_fnv1a64'],'qemu_pid':3544,'stage':'Mount Drives prompt; select C next'}
(r/'evidence/progress.json').write_text(json.dumps(p,indent=2)+'\n')

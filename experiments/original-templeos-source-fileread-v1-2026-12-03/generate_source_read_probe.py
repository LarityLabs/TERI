from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "experiments/original-templeos-tokenizer-decode-v3-2026-12-03/TLMTEST.HC"
OUT = Path(__file__).resolve().parent
TARGET = OUT / "TLMTEST.HC"
PROBE = OUT / "READCHK.HC"

source = b'''U0 ProbeReadBase()
{
  I64 n,i;
  U8 *bytes;
  U64 hash;
  hash=0xCBF29CE484222325;
  bytes=FileRead("C:/TLMTEST.HC",&n);
  if(!bytes) { Print("SOURCE_READ_FAIL n=%d\\n",n); return; }
  for(i=0;i<n;i++) { hash^=bytes[i]; hash*=0x100000001B3; }
  Print("SOURCE_READ_OK bytes=%d fnv64=%X first=%d\\n",n,hash,bytes[0]);
  Free(bytes);
}
'''

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()

def fnv64(data: bytes) -> str:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return f"{h:016X}"

base = BASE.read_bytes()
expected_base_sha = "388C4B2E8B95F5C5984448F38835AD6E291666DD5BD52125C8172CCDB594AAAD"
if sha(base) != expected_base_sha:
    raise RuntimeError("Verified base source changed")
TARGET.write_bytes(base)
PROBE.write_bytes(source)
manifest = {
    "schema": "teri-original-templeos-source-fileread-probe-v1",
    "workspace": str(ROOT),
    "target": {"path": "TLMTEST.HC", "bytes": len(base), "sha256": sha(base), "fnv1a64": fnv64(base)},
    "probe": {"path": "READCHK.HC", "bytes": len(source), "sha256": sha(source)},
    "probe_function": "ProbeReadBase",
    "guest_markers": ["SOURCE_READ_OK", "SOURCE_READ_FAIL"],
    "guest_file_read": "C:/TLMTEST.HC",
    "limitations": [
        "This measures direct FileRead of one staged source file, not compiler parsing or execution.",
        "The host FNV-1a64 is only compared if the guest prints SOURCE_READ_OK."
    ]
}
(OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
print(json.dumps(manifest, indent=2, sort_keys=True))

from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
source_path=root.parent/"original-templeos-model-loader-compile-v1-2026-12-03"/"inputs"/"TLMTEST.HC"
source=source_path.read_bytes(); lines=source.splitlines(keepends=True)
if len(lines)<278 or lines[277].strip()!=b"{": raise SystemExit("source boundary changed: line 278 is not the tokenizer opening brace")
prefix=b"".join(lines[:278]); derived=prefix+b'  return 1;\r\n}\r\nPrint("TOKENIZER_SKELETON_OK");\r\n'
out=root/"inputs"/"TLMTEST.HC"; out.parent.mkdir(parents=True,exist_ok=True); out.write_bytes(derived)
manifest={"schema":"teri-exefile2-tokenizer-skeleton-manifest-v1","source":source_path.as_posix(),"source_size_bytes":len(source),"source_sha256":hashlib.sha256(source).hexdigest().upper(),"preserved_through_source_line":278,"preserved_prefix_sha256":hashlib.sha256(prefix).hexdigest().upper(),"derived":out.relative_to(root).as_posix(),"derived_size_bytes":len(derived),"derived_sha256":hashlib.sha256(derived).hexdigest().upper(),"transformation":"Preserve source lines 1-278 byte-for-byte through the original TLMTokenizerEncode signature and opening brace, replace its body with return 1, close the function, and append a marker.","model_staged":False}
(root/"inputs"/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps(manifest,indent=2))

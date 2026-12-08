from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
source_path=root.parent/"original-templeos-model-loader-compile-v1-2026-12-03"/"inputs"/"TLMTEST.HC"
source=source_path.read_bytes(); lines=source.splitlines(keepends=True)
idx=next((i for i,line in enumerate(lines) if line.startswith(b"I64 TLMTokenizerEncode(")),None)
if idx is None: raise SystemExit("tokenizer function boundary missing")
declaration=b"I64 TLMTokenizerError=0;\r\n"
derived=b"".join(lines[:idx])+declaration+b"".join(lines[idx:])
out=root/"inputs"/"TLMTEST.HC"; out.parent.mkdir(parents=True,exist_ok=True); out.write_bytes(derived)
manifest={"schema":"teri-tokenizer-error-global-probe-v1","source":source_path.as_posix(),"source_size_bytes":len(source),"source_sha256":hashlib.sha256(source).hexdigest().upper(),"inserted_declaration":declaration.decode().strip(),"derived":out.relative_to(root).as_posix(),"derived_size_bytes":len(derived),"derived_sha256":hashlib.sha256(derived).hexdigest().upper(),"transformation":"Insert exactly one global I64 TLMTokenizerError=0; immediately before the original TLMTokenizerEncode definition. All existing loader, tokenizer, and source-only ProbeLoad bytes remain unchanged.","model_staged":False}
(root/"inputs"/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
print(json.dumps(manifest,indent=2))

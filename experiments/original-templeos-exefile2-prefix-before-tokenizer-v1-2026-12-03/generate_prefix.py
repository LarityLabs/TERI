from pathlib import Path
import hashlib, json
root = Path(__file__).resolve().parent
source_path = root.parent / "original-templeos-model-loader-compile-v1-2026-12-03" / "inputs" / "TLMTEST.HC"
source = source_path.read_bytes()
lines = source.splitlines(keepends=True)
if len(lines) < 273 or lines[272].strip() != b"}":
    raise SystemExit("source boundary changed: line 273 is not the expected closing brace")
prefix = b"".join(lines[:273])
derived = prefix + b'Print("PREFIX_BEFORE_TOKENIZER_OK");\r\n'
out = root / "inputs" / "TLMTEST.HC"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(derived)
manifest = {"schema":"teri-exefile2-prefix-manifest-v1","source":source_path.as_posix(),"source_size_bytes":len(source),"source_sha256":hashlib.sha256(source).hexdigest().upper(),"prefix_through_source_line":273,"prefix_line_sha256":hashlib.sha256(prefix).hexdigest().upper(),"derived":out.relative_to(root).as_posix(),"derived_size_bytes":len(derived),"derived_sha256":hashlib.sha256(derived).hexdigest().upper(),"transformation":"Preserve source lines 1-273 byte-for-byte through the TLMModelLoadV1 closing brace, then append a top-level print marker. The tokenizer function and ProbeLoad entrypoint are omitted.","model_staged":False}
(root / "inputs" / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
print(json.dumps(manifest, indent=2))

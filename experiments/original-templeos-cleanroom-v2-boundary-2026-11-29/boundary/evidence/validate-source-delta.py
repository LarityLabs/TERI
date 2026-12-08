from pathlib import Path
import hashlib,json,sys
p=Path(sys.argv[1]); data=p.read_bytes(); prefix=data[:10691]; suffix=data[10691:]
expected=b'\nPrint("PROBE_FILE_PARSE_DONE");\n'
result={"total_size":len(data),"original_prefix_size":len(prefix),"original_prefix_sha256":hashlib.sha256(prefix).hexdigest().upper(),"expected_original_prefix_sha256":"CE68781D33158EC7558F3027E6BAAD838D961DEED261FDD9185D419AD0836B3E","suffix_ascii":suffix.decode("ascii"),"appended_statement_exact":suffix==expected}
assert result["original_prefix_sha256"]==result["expected_original_prefix_sha256"] and result["appended_statement_exact"],result
print(json.dumps(result,indent=2))

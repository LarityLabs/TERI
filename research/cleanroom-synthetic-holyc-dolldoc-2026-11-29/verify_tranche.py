from __future__ import annotations
import ast, hashlib, json, re, sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from tools import doldoc

def sha(b): return hashlib.sha256(b).hexdigest()
def fail(m): raise SystemExit('FAIL: '+m)
def expected(f,v):
 a=v+2;b=v+5
 if f=='add_pair': return a+b
 if f=='multiply_pair': return a*b
 if f=='absolute_value': return a
 if f=='maximum_pair': return max(a,b)
 if f=='clamp_value': return max(v+1,min(v+5 if v%2==0 else v+10,v+8))
 if f=='sum_range': return sum(range(v+1,v+5))
 fail('unknown family '+f)
def main():
 raw=(HERE/'records.jsonl').read_bytes(); rows=[json.loads(x) for x in raw.decode('ascii').splitlines()]
 manifest=json.loads((HERE/'manifest.json').read_text(encoding='ascii'))
 if sha(raw)!=manifest['records_jsonl_sha256']: fail('dataset hash mismatch')
 if sha((HERE/'generate_tranche.py').read_bytes())!=manifest['generator_sha256']: fail('generator hash mismatch')
 if len(rows)!=120 or len({r['id'] for r in rows})!=120: fail('count or id uniqueness')
 if len({r['text'] for r in rows})!=120: fail('duplicate text')
 counts=Counter(r['split'] for r in rows)
 if counts!=Counter({'train':80,'validation':20,'final_eval':20}): fail(f'split counts {counts}')
 families={}
 for r in rows:
  if r['source_file']!='generate_tranche.py' or r['source_declaration']!=manifest['source_declaration']: fail('provenance mismatch')
  if r['license_basis']!=manifest['license_basis'] or r['rights_status']!='original_task_authored_intended_cc0': fail('rights labeling mismatch')
  canonical={k:v for k,v in r.items() if k!='record_sha256'}
  rh=sha(json.dumps(canonical,sort_keys=True,separators=(',',':')).encode('ascii'))
  if rh!=r['record_sha256'] or manifest['record_hashes'].get(r['id'])!=rh: fail('record hash mismatch '+r['id'])
  key=f"{r['domain']}:{r['family']}"; families.setdefault(key,set()).add(r['split'])
  if r['split']!=manifest['family_splits'][key] or len(families[key])>1: fail('family split leakage')
  if r['domain']=='holyc':
   code=r['holyc_code']
   if not re.fullmatch(r'I64 teri_[a-z_]+_\d{2}\(I64 [a-z]+(?:, I64 [a-z]+){0,2}\) \{ return [^;{}]+; \}',code): fail('HolyC shape invalid '+r['id'])
   if code.count('(')!=code.count(')') or code.count('{')!=code.count('}'): fail('HolyC delimiter mismatch')
   if r['expected_integer']!=expected(r['family'],r['variant']): fail('arithmetic mismatch '+r['id'])
   if not r['call_args'] or not all(isinstance(x,int) for x in r['call_args']): fail('invalid call args')
  elif r['domain']=='doldoc':
   nodes=doldoc.parse(r['doldoc_source'])
   if doldoc.serialize(nodes)!=r['doldoc_source']: fail('DolDoc roundtrip mismatch '+r['id'])
   if not nodes: fail('empty DolDoc parse')
  else: fail('unknown domain')
 print(f'PASS records={len(rows)} split_counts={dict(counts)} domains={dict(Counter(r["domain"] for r in rows))}')
 print('PASS record text uniqueness; source provenance; family-disjoint splits; record hash and output hash; HolyC signature/delimiter/arithmetic checks; DolDoc host-parser parse/roundtrip')
if __name__=='__main__': main()

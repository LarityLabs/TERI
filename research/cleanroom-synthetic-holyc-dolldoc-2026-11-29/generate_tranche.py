from __future__ import annotations
import hashlib, json, re, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
DATA=OUT/'records.jsonl'
AUTHOR='Larity Labs-authored original examples for this task; clean-room deterministic generator'
SOURCE='Only original literals and formulas in generate_tranche.py; no external source text or payload'
LICENSE='CC0 intended; no rights asserted beyond any rights Larity Labs holds in these originals'
H_FAMS=['add_pair','multiply_pair','absolute_value','maximum_pair','clamp_value','sum_range']
D_FAMS=['plain_note','color_label','bold_label','underlined_label','inverted_status','page_break_note']
SPLIT={0:'train',1:'train',2:'train',3:'train',4:'validation',5:'final_eval'}
WORDS=['copper','willow','delta','quartz','meadow','lantern','cedar','ripple','cobalt','saffron']

def sha(b): return hashlib.sha256(b).hexdigest()
def hc(f,v):
    a=v+2; b=v+5; name=f'teri_{f}_{v+1:02d}'
    if f=='add_pair': args=[a,b]; expr='a + b'; ans=a+b; sig='I64 a, I64 b'
    elif f=='multiply_pair': args=[a,b]; expr='a * b'; ans=a*b; sig='I64 a, I64 b'
    elif f=='absolute_value': args=[-a]; expr='x < 0 ? -x : x'; ans=a; sig='I64 x'
    elif f=='maximum_pair': args=[a,b]; expr='a > b ? a : b'; ans=max(a,b); sig='I64 a, I64 b'
    elif f=='clamp_value':
        lo=v+1; hi=v+8; x=v+5 if v%2==0 else v+10; args=[x,lo,hi]; expr='x < lo ? lo : (x > hi ? hi : x)'; ans=max(lo,min(x,hi)); sig='I64 x, I64 lo, I64 hi'
    else:
        lo=v+1; hi=v+4; args=[lo,hi]; expr='(lo + hi) * (hi - lo + 1) / 2'; ans=sum(range(lo,hi+1)); sig='I64 lo, I64 hi'
    return f'I64 {name}({sig}) {{ return {expr}; }}',args,ans

def dd(f,v):
    word=WORDS[v]; n=v+1
    table={
      'plain_note':f'Field note {n}: {word} marker recorded for tray {n}.',
      'color_label':f'$FG,{v%7+1}$Sample {word}{n}$FG$ is ready.',
      'bold_label':f'$TX+BD,"Batch {n}"$ count {n} is logged.',
      'underlined_label':f'$TX+UL,"{word} tag {n}"$ recorded at station {n}.',
      'inverted_status':f'$TX+IV,"Status {n}"$ review remains open.',
      'page_break_note':f'Page note {n}.$BK$Follow-up {word} entry {n}.'}
    return table[f]

def main():
    rows=[]; family_splits={}
    for domain,fams in [('holyc',H_FAMS),('doldoc',D_FAMS)]:
      for fi,fam in enumerate(fams):
        family_splits[f'{domain}:{fam}']=SPLIT[fi]
        for v in range(10):
          rid=f'CR29-{domain.upper()}-{fi+1:02d}-{v+1:02d}'
          row={'id':rid,'domain':domain,'family':fam,'family_index':fi,'variant':v,'split':SPLIT[fi],
               'author_tool_model':AUTHOR,'source_file':'generate_tranche.py','source_symbol':f'{domain}:{fam}',
               'source_declaration':SOURCE,'license_basis':LICENSE,'rights_status':'original_task_authored_intended_cc0'}
          if domain=='holyc':
            code,args,answer=hc(fam,v); row.update(holyc_code=code,call_args=args,expected_integer=answer)
            row['text']=f'HolyC function example:\n{code}\nCall: {code.split("(")[0].split()[-1]}({", ".join(map(str,args))}); result: {answer}.'
          else:
            src=dd(fam,v); row.update(doldoc_source=src); row['text']=f'DolDoc markup example:\n{src}'
          row['record_sha256']=sha(json.dumps(row,sort_keys=True,separators=(',',':')).encode('ascii'))
          rows.append(row)
    raw=('\n'.join(json.dumps(r,sort_keys=True,separators=(',',':')) for r in rows)+'\n').encode('ascii')
    DATA.write_bytes(raw)
    manifest={'dataset_id':'teri-cleanroom-synthetic-holyc-dolldoc-2026-11-29','record_count':len(rows),
      'domains':{'holyc':60,'doldoc':60},'split_counts':{s:sum(r['split']==s for r in rows) for s in ('train','validation','final_eval')},
      'family_splits':family_splits,'generator':'generate_tranche.py','generator_sha256':sha(Path(__file__).read_bytes()),
      'records_jsonl_sha256':sha(raw),'record_hashes':{r['id']:r['record_sha256'] for r in rows},
      'source_declaration':SOURCE,'author_tool_model':AUTHOR,'license_basis':LICENSE,'external_materials':[],
      'validation':'host-side exact arithmetic and structural checks; DolDoc parsed by TERI tools/doldoc.py; no Aiwnios/QEMU used',
      'limitations':['Not run through Aiwnios or original TempleOS.','Host parser covers a limited non-executing DolDoc subset and does not validate rendering.','Synthetic examples do not establish model capability or dataset-wide independence.']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='ascii')
    print(f'Wrote {len(rows)} rows; {manifest["split_counts"]}; sha256={sha(raw)}')
if __name__=='__main__': main()

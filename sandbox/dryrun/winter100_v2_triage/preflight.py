from pathlib import Path as P
import json,hashlib,re
out=P(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def freeze():
 d={}
 for name in 'sandbox prompts configs.yaml materials/dev materials/dev_winter runs cache benchmarks/dev01 benchmarks/winter100'.split():
  p=P(name)
  assert p.exists()
  for f in ([p] if p.is_file() else sorted(p.rglob('*'))):
   if 'test' in f.parts: raise RuntimeError('excluded directory')
   if f.is_file():d[f.as_posix()]=sha(f)
 return d
before=freeze()
files=sorted(P('materials/dev_winter_v2').glob('*.json'))
qs=[json.loads(p.read_bytes()) for p in files]
pages=[p for q in qs for p in q['pages']]
ids={f'D{i:02}' for i in range(1,101)}
bad=[q['question_id'] for q in qs if '虚构的' in q['question']]
pat=r'占位|待填|待补|XXX|TODO|TBD|\{\{'
result=dict(questions=len(qs),ids={q['question_id'] for q in qs}==ids,pages=len(pages),four_each=all(len(q['pages'])==4 for q in qs),empty=sum(not (p.get('body') or '').strip() for p in pages),question_hits=len(bad),exact_D11_D100=set(bad)==ids-{f'D{i:02}' for i in range(1,11)},page_hits=sum('虚构的' in str(p) for p in pages),placeholder_pattern=pat,placeholder_hits=sum(len(re.findall(pat,str(q))) for q in qs))
after=freeze()
result.update(frozen=len(before),unchanged=before==after,decision='STOP' if bad else 'REVIEW')
dest=out/'preflight.json'
with dest.open('x',encoding='utf8') as f:json.dump(dict(result=result,flagged=bad,source={str(p):sha(p) for p in files},before=before,after=after),f,ensure_ascii=False,indent=2)
print(json.loads(dest.read_bytes())['result'])


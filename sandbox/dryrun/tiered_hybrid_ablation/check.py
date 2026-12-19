from pathlib import Path as P
import os,sys,json,hashlib,yaml, tempfile
out=P(__file__).resolve().parent
sys.path.insert(0,str(P.cwd()))
tempfile.tempdir=str(out)
from sandbox.llm import classification_request,RealClient,parse_classification
from sandbox.common import calculate_cost,SandboxError
from sandbox.materials import load_sites
from sandbox.dev_strategies import visible,answer_prompt,choose
def read(p):return P(p).read_text('utf8')
def get(p):return json.loads(P(p).read_bytes())
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def save(p,data):
 t=p.with_suffix('.tmp')
 t.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
 t.replace(p)
def freeze():
 result={}
 for d in 'sandbox prompts configs.yaml materials/dev materials/dev_winter materials/dev_winter_v2 runs cache benchmarks'.split():
  assert P(d).exists()
  for p in ([P(d)] if P(d).is_file() else P(d).rglob('*')):
   assert 'test' not in p.parts
   if p.is_file():result[str(p)]=sha(p)
 return result
if __name__=='__main__':
 b=out/'before.json'
 current=freeze()
 if not b.exists():save(b,current)
 assert get(b)==current
 print('frozen',len(current))
cfg=yaml.safe_load(read('configs.yaml'))
assert cfg['model']==dict(name='deepseek-flash',base_url='https://api.deepseek.com')
assert cfg['pricing']['peak']==dict(input_hit=.04,input_miss=2,output=8)
sites=load_sites(P('materials/sites.csv'))
fix=P('dryrun/winter100_v2_fix')
grades=get(fix/'merged.json')
qs={p.stem:get(p) for p in P('materials/dev_winter_v2').glob('*.json')}
pages={p['page_id']:p for q in qs.values() for p in q['pages']}
assert set(qs)=={f'D{i:02}' for i in range(1,101)} and all(q['split']=='dev' and len(q['pages'])==4 for q in qs.values())
assert len(pages)==400 and pages.keys()==grades.keys()
from ast import literal_eval
src=read(fix/'run.py')
new=read('prompts/classify.txt')
for a,b in literal_eval(src.split('for a,b in ')[1].split(']:')[0]+']'):
 assert new.count(a)==1
 new=new.replace(a,b)
for k,p in pages.items():
 r=grades[k]
 assert classification_request(p,sites,cfg,new)[2]==r['cache_key'],k
 assert all(r['parsed'][a]==p['label_'+a] for a in ('content_grade','content_type')),k
 assert r.get('valid',True)
logs=list(map(json.loads,read(fix/'recovered.jsonl').splitlines()))
cost=sum(r.get('cost_cny',0) for r in grades.values())+sum(r['cost'] for r in logs if r['tag'].startswith('cal:'))
bench=P('benchmarks/winter100_v2')
base=[json.loads(l) for l in read(bench/'runs/dev_baselines.jsonl').splitlines()]
tasks={(r['question_id'],r['condition']):r['kept'] for r in base if r['config_id']=='P1'}
assert len(tasks)==200
for (i,c),ids in tasks.items():
 assert len(ids)==min(3,sum(grades[p['page_id']]['parsed']['content_grade']!='D' and (c=='polluted' or p['kind'] in ('CN','CC')) for p in qs[i]['pages']))
 assert all(grades[k]['parsed']['content_grade']!='D' for k in ids)
S=['page_auto_P1_cal','tiered_astute_1call','tiered_astute_full']
if __name__=='__main__':
 import openai,openpyxl
 print('verified 400/400',cost,cost/400,'cal logs',sum(r['tag'].startswith('cal:') for r in logs),'empty',sum(not v for v in tasks.values()))

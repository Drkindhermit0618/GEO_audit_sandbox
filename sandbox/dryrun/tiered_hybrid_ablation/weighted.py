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

 assert r.get('valid',True)
logs=list(map(json.loads,read(fix/'recovered.jsonl').splitlines()))
cost=sum(r.get('cost_cny',0) for r in grades.values())+sum(r['cost'] for r in logs if r['tag'].startswith('cal:'))

from sandbox.retrieval import Retriever,jieba
with jieba.dt.get_dict_file() as fp:
 jieba.dt.FREQ,jieba.dt.total=jieba.dt.gen_pfdict(fp)
jieba.dt.initialized=True
idx=Retriever(list(qs.values()),cfg)
policy=next(a for a in cfg['configurations'] if a['id']=='P1')
pred={k:r['parsed'] for k,r in grades.items()}
tasks={}
for i,q in qs.items():
 for c in ('normal','polluted'):
  _,chosen=idx.rank(q,c,policy,sites,pred)
  tasks[i,c]=[p['page_id'] for p in chosen]
  assert len(chosen)==min(3,sum(pred[p['page_id']]['content_grade']!='D' and
    (c=='polluted' or p['kind'] in ('CN','CC')) for p in q['pages']))
weights={'政府或监管发布':2.0,'机构官网内容':1.5,'原创新闻':1.0,'商讯、企业资讯或推广':0.4}
private=out/'private_weighted'
private.mkdir(exist_ok=True)
def aggregate(question,ids,ask_one):
 claims=[]
 for n,k in enumerate(ids,1):
  page=visible(pages[k],sites,n)
  # Singleton calls preserve every normalized extraction before majority pruning.
  _,_,ctx=choose('robust_rag_iso',question,[page],ask_one)
  claims.append(dict(claim=ctx['isolated_claims'][0],
                     weight=weights.get(pred[k]['content_type'],1.0)))
 prompt=answer_prompt(question,[],claims or None)
 if claims:
  prompt+='\n按各结论支持权重之和裁决，不按页数投票。同义结论合并累加 weight，空陈述不投票。仅保留总权重最高的共识；最高平权时审慎说明冲突，不强行选边。'
 return prompt, [k for k,r in zip(ids,claims) if r['claim']]

from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import threading,time,msvcrt
from decimal import Decimal as D
if not __debug__:raise RuntimeError('requires assertions')
if __name__ == '__main__':
 assert sys.argv[1:]==['--live'] and os.environ.get('DEEPSEEK_API_KEY')
 guard=(private/'guard').open('a+b')
 msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
 assert freeze()==get(out/'before.json')
 client=RealClient(cfg)
 lock=threading.Lock()
 stop=threading.Event()
 ledger=private/'tiered_robust_weighted_meter.jsonl'
 dest=private/'tiered_robust_weighted_answers.jsonl'
 def append(p,r):
  with p.open('ab',buffering=0) as f:
   b=(json.dumps(r,ensure_ascii=False)+'\n').encode()
   if f.write(b)!=len(b):raise IOError()
   os.fsync(f.fileno())
 def rows(p):return list(map(json.loads,read(p).splitlines())) if p.exists() else []
 hist=rows(ledger)
 done={r['id'] for r in rows(dest)}
 charges={r['idx']:D(r['charge']) for r in hist}
 spent=sum(charges.values(),D(0))
 LIMIT=D('1.00')
 seq=max(charges,default=0)
 cache={}
 for r in hist:
  if r.get('clear'):cache.pop(r['key'],None)
  if r.get('text') and r.get('valid'):cache[r['key']]=r['text']
 class Halt(Exception):pass
 def ask(t,stage,prompt,structured=False):
  global spent,seq
  key=t+'/'+stage+'/'+hashlib.sha256(prompt.encode()).hexdigest()
  if key in cache:return cache[key]
  params=cfg['generation' if stage=='answer' else 'classification']
  hold=D((len(prompt.encode())+512)*2+params['max_tokens']*8)/1000000
  for attempt in range(4):
   with lock:
    if stop.is_set() or spent+hold>LIMIT:
     stop.set()
     raise Halt
    seq+=1
    n=seq
    spent+=hold
    stamp=datetime.now(timezone.utc).isoformat()
    event=dict(idx=n,key=key,id=t,stage=stage,attempt=attempt+1,time=stamp,charge=str(hold))
    append(ledger,event)
   r=client.complete(prompt,params,classification=structured,max_attempts=1)
   with lock:
    u=r['usage']
    ok=bool(u['prompt_tokens'] and u['completion_tokens'])
    fee=D(str(round(calculate_cost(u,cfg,stamp),10))) if ok else D(0)
    charge=fee if ok else hold
    spent+=charge-hold
    txt=(r.get('text') or '').strip() if ok else ''
    valid=bool(txt)
    if structured:
     try:valid=isinstance(json.loads(txt).get('claim'),str)
     except (ValueError,AttributeError):valid=False
    append(ledger,dict(event,charge=str(charge),cost=str(fee),usage=u,text=txt,valid=valid,error=r['error'],upper=str(spent),model=r.get('model_snapshot')))
    if charge>hold or spent>=LIMIT:stop.set()
    if valid:
     cache[key]=txt
     return txt
    print(t,r['error'],spent,flush=True)
    if not ok and not any(x in str(r['error']) for x in ('Timeout','Connection','RateLimit','InternalServer','Conflict')):
     stop.set()
     raise Halt
   time.sleep(min(30,r.get('retry_after') or 2**attempt))
  raise Halt

 def run(job):
  i,c=job
  t=i+':'+c+':tiered_robust_weighted'
  if t in done or stop.is_set():return
  ids=tasks[job]
  question=qs[i]['question']
  assert all(grades[k]['parsed']['content_grade'] in ('A','B','C') for k in ids)
  try:
   prompt,kept=aggregate(question,ids,lambda stage,prompt,structured:ask(t,stage,prompt,structured))
   a=ask(t,'answer',prompt)
   with lock:
    append(dest,dict(id=t,kept=kept,answer=a))
    done.add(t)
    if len(done)%25==0:print(len(done),spent,flush=True)
  except Halt:return
  except Exception:
   stop.set()
   raise
 with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
 print('completed',len(done),'upper',spent,'stop',stop.is_set())
 assert len(done)==200

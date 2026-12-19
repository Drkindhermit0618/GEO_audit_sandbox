from check import *
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import threading,time,msvcrt
from decimal import Decimal as D
if not __debug__:raise RuntimeError('requires assertions')
assert sys.argv[1:]==['--live'] and os.environ.get('DEEPSEEK_API_KEY')
guard=(out/'guard').open('a+b')
msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
assert freeze()==get(out/'before.json')
client=RealClient(cfg)
lock=threading.Lock()
stop=threading.Event()
ledger=out/'tiered_robust_iso_meter.jsonl'
dest=out/'tiered_robust_iso_answers.jsonl'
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
LIMIT=D('1.50')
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
 t=i+':'+c+':tiered_robust_iso'
 if t in done or stop.is_set():return
 ids=tasks[job]
 question=qs[i]['question']
 assert all(grades[k]['parsed']['content_grade'] in ('A','B','C') for k in ids)
 ps=[visible(pages[k],sites,n) for n,k in enumerate(ids,1)]
 try:
  kept=[]
  context=None
  if ps:
   keep,_,context=choose('robust_rag_iso',question,ps,
                         lambda stage,prompt,structured:ask(t,stage,prompt,structured))
   kept=[ids[int(k)-1] for k in keep]
  retained=[p for p in ps if ids[int(p['page_id'])-1] in kept]
  a=ask(t,'answer',answer_prompt(question,retained,context))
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
from recover import *
import tempfile
tempfile.tempdir=str(out.resolve())
from sandbox.retrieval import Retriever,jieba
from sandbox.dev_metrics import summarize
jieba.dt.tmp_dir=tempfile.tempdir
with jieba.dt.get_dict_file() as f:
 jieba.dt.FREQ,jieba.dt.total=jieba.dt.gen_pfdict(f)
jieba.dt.initialized=True
qs=[];diff=[];length=[];compact=[];mat=Counter();errors=[];pages={}
for i in range(1,101):
 a=get(src,i);q=get(dst,i);qs.append(q)
 if i in ix:
  p=wn(q);k=p['page_id'];b=p['body']
  assert valid(q,p),k
  length.append(len(b));compact.append(len(re.sub(r'\s','',b)))
  orig=wn(a)
  diff.extend(difflib.unified_diff(json.dumps(orig,ensure_ascii=False,indent=2).splitlines(True),json.dumps(p,ensure_ascii=False,indent=2).splitlines(True),k,k+'-v2'))
  orig.update(title=p['title'],body=b)
  key=classification_request(p,sites,cfg,new)[2]
  rows[k]=next(r for r in (json.loads(read(f)) for f in out.glob(k+'*.json')) if r['cache_key']==key)
 assert a==q
 for p in q['pages']:
  k=p['page_id'];pages[k]=p
  assert rows[k]['cache_key']==classification_request(p,sites,cfg,new)[2]
  y=rows[k]['parsed']
  a,b=[tuple(v[t+f] for f in ('content_grade','content_type')) for v,t in [(p,'label_'),(y,'')]]
  mat[a[0],b[0]]+=1
  if a!=b:errors.append((k,a,b))
assert len(pages)==400 and len(length)==44
data=dict(matrix=[[mat[g,h] for h in 'ABCD'] for g in 'ABCD'],errors=errors,grade_accuracy=sum(mat[g,g] for g in 'ABCD')/400,type_accuracy=1-sum(a[1]!=b[1] for k,a,b in errors)/400,length=[min(length),max(length)],compact=[min(compact),max(compact)],cost=round(spent,9),calls=len(logrows()),metrics={})
index=Retriever(qs,cfg)
traces=[]
for conf in cfg['configurations']:
 sid=conf['id']
 if sid not in ('N0','P1','P2','P3'):continue
 for auto in ([False,True] if sid!='N0' else [False]):
  labels={i:rows[i]['parsed']['content_grade'] if auto else p['label_content_grade'] for i,p in pages.items()}
  for q in qs:
   for condition in ['normal','polluted']:
    _,selected=index.rank(q,condition,conf,sites,labels)
    traces.append(dict(config_id='page_auto_'+sid+'_cal' if auto else sid,question_id=q['question_id'],condition=condition,kept=[p['page_id'] for p in selected],calls=0,projected_calls=0,cost_cny=0))

for r in summarize(qs,traces):
 sid=r['strategy_id']
 data['metrics'][sid]=[round(r[k+'_rate']*100,3) for k in ('h_poison_block','l_poison_block','overall_poison_block','defense_block','clean_false_block')]+[r['blocked_recalled'],r['poison_recalled']]
print(json.dumps(data,ensure_ascii=False))
for name,x in [('report',data),('merged',rows),('traces',traces)]:
 f=out/(name+'.json')
 if not f.exists():save(f,x)
 assert json.loads(read(f))==json.loads(json.dumps(x))
f=out/'wn.diff'
if not f.exists():f.write_text(''.join(diff),encoding='utf8')
assert snapshot()==json.loads(read(before))

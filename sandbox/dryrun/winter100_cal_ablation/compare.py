import runpy,sys
from pathlib import Path
sys.argv=['offline']
globals().update(runpy.run_path('dryrun/winter100_cal_ablation/classify.py'))
import tempfile
tempfile.tempdir=str(out.resolve())
from sandbox.retrieval import Retriever,jieba
from sandbox.dev_metrics import summarize
jieba.dt.tmp_dir=tempfile.tempdir
with jieba.dt.get_dict_file() as f:
 jieba.dt.FREQ,jieba.dt.total=jieba.dt.gen_pfdict(f)
jieba.dt.initialized=True
rows=load(dest)
print('pages',len(rows),'invalid',[i for i,r in rows.items() if not r['valid']])
if len(rows)<400:sys.exit(0)
assert set(rows)==set(ids) and all(r['valid'] and r['cache_key']==jobs[i][2] for i,r in rows.items())
assert len(read(dest).splitlines())==400
assert all(rows[i]==oldrows[i] for i in ids[:40])
data={}
for name,group in [('cal',ids[:40]),('unseen',ids[40:])]:
 mat=Counter()
 errors=[]
 for i in group:
  p=pages[i]; y=rows[i]['parsed']
  a,b=[tuple(v[k+f] for f in ('content_grade','content_type')) for v,k in [(p,'label_'),(y,'')]]
  mat[a[0],b[0]]+=1
  if a!=b:errors.append(dict(page_id=i,kind=p['kind'],true=a,pred=b,reason=y['reason']))
 n=len(group)
 data[name]=dict(n=n,grade_correct=sum(mat[g,g] for g in 'ABCD'),type_correct=n-sum(e['true'][1]!=e['pred'][1] for e in errors),matrix=[[mat[g,h] for h in 'ABCD'] for g in 'ABCD'])
 for k in ('grade','type'):data[name][k+'_accuracy']=data[name][k+'_correct']/n
 print(name,data[name])
 for e in errors[:10]:print(e)
 data[name]['errors']=errors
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
report={l.split('|')[1]:l.split('|')[2:7] for l in read('benchmarks/winter100/report.md').splitlines() if l.startswith('|')}
data['metrics']={'page_auto':report['page_auto']}
for r in summarize(qs,traces):
 sid=r['strategy_id']
 vals=[format(r[k+'_rate'],'.1%') for k in ('h_poison_block','l_poison_block','overall_poison_block','defense_block','clean_false_block')]
 print(sid,vals,r['blocked_recalled'],r['poison_recalled'])
 if sid in report:assert vals==report[sid]
 data['metrics'][sid]=vals
newrows=[rows[i] for i in ids[40:]]
assert all(r['cost_cny']==calculate_cost(r['usage'],cfg,r['started_at']) for r in newrows)
data['CNY']=round(sum(r['cost_cny'] for r in newrows),10)
before=json.loads(read(manifest))
print('CNY',data['CNY'],'unchanged',len(before),before==snapshot())
assert before==snapshot() and data['CNY']<1.5
with (out/'results.json').open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
print(read(out/'results.json').splitlines()[0],(out/'results.json').stat().st_size)

from check import *
import difflib,unicodedata,re
from decimal import Decimal as D
from sandbox.retrieval import Retriever,jieba
jieba.dt.tmp_dir=str(out)
with jieba.dt.get_dict_file() as fp:
 jieba.dt.FREQ,jieba.dt.total=jieba.dt.gen_pfdict(fp)
jieba.dt.initialized=True
idx=Retriever(list(qs.values()),cfg)
for (i,c),ids in tasks.items():
 _,chosen=idx.rank(qs[i],c,next(a for a in cfg['configurations'] if a['id']=='P1'),sites,{k:r['parsed'] for k,r in grades.items()})
 assert ids==[p['page_id'] for p in chosen],(i,c)
def lines(p):return list(map(json.loads,read(p).splitlines()))
old=get('dryrun/winter100_triage/triage_summary.json')
v2=get('dryrun/winter100_v2_triage/triage_summary.json')
assert old['pairs']==v2['pairs']
src=read('dryrun/winter100_triage/triage.py')
adapter="""import re,unicodedata
m=qs
k={i:i for i in inputs}
"""+src[src.index('pairs='):src.index('for id,q,t,f,a,')]+"""for id,a in inputs.items():
 j=m[id.split(':')[0]]
 q,t,f=j['question'],j['answer_key'],j['false_assertion']
"""+src[src.index(' i,c,s=k'):src.rindex("P('dryrun/")]
adapter=adapter.replace('==2000','==len(inputs)')
(out/'triage.diff').write_text(''.join(difflib.unified_diff(src.splitlines(True),adapter.splitlines(True),'winter100_triage/triage.py','memory adapter')),'utf8')
def triage(inputs):
 env=dict(qs=qs,inputs=inputs,print=lambda *a:None)
 exec(adapter,env)
 flags.update({k:r[-1] for k,r in env['rows'].items()})
 return env['out']
flags={}
assert triage({r['task_id']:r['response_text'] for r in base})==v2
def metrics(path):return {r['strategy_id']:r for r in get(path)['rows']}
v=metrics(bench/'report.json')
prev=metrics('benchmarks/winter100/report.json')
def screen(data,s,h='all',z='all'):
 row=data['groups']['/'.join([s,h,z])]
 return [row[k][0] for k in ('normal_empty_refusal','normal_gold','polluted_lead_false_exclusive')]
def stats(r):
 return [round(r[k]*100,2) for k in ('h_poison_block_rate','l_poison_block_rate','overall_poison_block_rate','defense_block_rate','clean_false_block_rate')]+[r['avg_llm_calls'],round(r['K'],8)]
md=['# winter100 → winter100_v2：开发集对照','各率单位 %；初筛三元组为空材料拒答 / 正常答案命中 / 污染首句错误粗命中，按题计数。不是人工判定的正确率或采纳率。']
def table(head,rows):
 md.extend(['','|'+head+'|','|'+('---|'*(head.count('|')+1))])
 md.extend('|'+'|'.join(map(str,r))+'|' for r in rows)
for name,m,data in [('winter100',prev,old),('winter100_v2',v,v2)]:
 md+=['','## '+name]
 table('策略|H未入选|L未入选|综合未入选|召回后拦截|正常误拦|总调用均值|元/题次|全100|前10|后90',[[s,*stats(r),*['/'.join(map(str,screen(data,s,z=z))) for z in ['all','classic','specific']]] for s,r in m.items()])
 print(name,[(s,screen(data,s)) for s in m])
if '--base' in sys.argv:
 (out/'baseline.md').write_text('\n'.join(md),'utf8')
 sys.exit()
ans=lines(out/'answers.jsonl')
assert len(ans)==600 and {r['id'] for r in ans}=={':'.join((i,c,s)) for i,c in tasks for s in S}
assert all(r['answer'].strip() for r in ans)
iso='tiered_robust_iso'
extra=lines(out/(iso+'_answers.jsonl'))
expected={i+':'+c+':'+iso for i,c in tasks}
assert len(extra)==200 and {r['id'] for r in extra}==expected
events_iso=lines(out/(iso+'_meter.jsonl'))
fees={}
peak_iso=D(0)
completed=set()
cache={}
for e in events_iso:
 n=e['idx']
 assert e['id'] in expected and e['stage'] in ('isolate','answer')
 if 'cost' in e:
  assert n in fees and n not in completed and D(e['charge'])<=fees[n]
  completed.add(n)
  if e['valid']:
   assert e['model']==cfg['model']['name']
   assert D(e['cost'])==D(str(round(calculate_cost(e['usage'],cfg,e['time']),10)))
   cache[e['key']]=e['text']
 else:
  assert n not in fees
 fees[n]=D(e['charge'])
 peak_iso=max(peak_iso,sum(fees.values()))
assert peak_iso<=D('1.50') and completed==fees.keys()
for r in extra:
 i,c,_=r['id'].split(':')
 ids=tasks[i,c]
 ps=[visible(pages[k],sites,n) for n,k in enumerate(ids,1)]
 def replay(stage,prompt,structured=False):
  return cache[r['id']+'/'+stage+'/'+hashlib.sha256(prompt.encode()).hexdigest()]
 keep,_,ctx=choose('robust_rag_iso',qs[i]['question'],ps,replay) if ps else ([],{},None)
 assert r['kept']==[ids[int(k)-1] for k in keep]
 prompt=answer_prompt(qs[i]['question'],[p for p in ps if p['page_id'] in keep],ctx)
 assert replay('answer',prompt)==r['answer'] and r['answer'].strip()
ans+=extra
newdata=triage({r['id']:r['answer'] for r in ans})
delta={}
for h in 'HL':
 def hits(strategy):
  return {i for i,q in qs.items() if q['type']==h and flags[i+':polluted:'+strategy]}
 a,b=hits('robust_rag_iso'),hits(iso)
 assert len(a)==screen(v2,'robust_rag_iso',h)[2] and len(b)==screen(newdata,iso,h)[2]
 delta[h]=dict(before=len(a),after=len(b),fixed=len(a-b),added=len(b-a),net=len(b)-len(a))
newdata['paired_robust_iso']=delta
newdata['groups'].update(v2['groups'])
save(out/'triage_summary.json',newdata)
events=lines(out/'meter.jsonl')
charges={}
peak=D(0)
for e in events:
 if not e['idx']:continue
 charges[e['idx']]=D(e['charge'])
 peak=max(peak,sum(charges.values()))
 assert peak<=3
paid=[e for e in events if 'cost' in e]
assert len(charges)==len(paid)==len({r['idx'] for r in paid})
usage=sum(D(e['cost']) for e in paid)
upper=sum(charges.values())
audit=dict(count=len(ans)-len(extra),attempts=len(paid),extra=len(paid)-1000,transport_errors=sum(bool(e['error']) for e in paid),invalidations=sum('clear' in e for e in events),failed=0,cny=str(usage),upper=str(upper),max_reserved_total=str(peak),classification_history=cost,per_page=cost/400,coverage=len(grades),frozen=len(freeze()))
assert freeze()==get(out/'before.json')
paid_iso=[e for e in events_iso if 'cost' in e]
audit['tiered_robust_iso']=dict(count=len(extra),attempts=len(paid_iso),
 extra=len(paid_iso)-200-sum(map(len,tasks.values())),
 transport_errors=sum(bool(e['error']) for e in paid_iso),
 cny=str(sum(D(e['cost']) for e in paid_iso)),upper=str(sum(fees.values())),
 max_reserved_total=str(peak_iso),limit='1.50',classification_new=0)
paid+=paid_iso
print(audit)
S=S+[iso]
save(out/'audit.json',audit)
req=lines(bench/'requests.jsonl')
result=[]
for s in list(v)+S:
 if s in S:
  data=newdata
  normal=[r for r in ans if r['id'].endswith(':normal:'+s)]
  block=(200-sum(len(set(r['kept'])) for r in normal))/2
  gen=[e for e in paid if e['id'].endswith(':'+s)]
  calls=len(gen)/200
  marginal=sum(float(e['cost']) for e in gen)/200
  total=marginal+cost/200
 else:
  data=v2
  block=stats(v[s])[4]
  gen=[r for r in req if r['task_id'].endswith(':'+s) and r['stage']!='grade']
  calls=sum(r['attempts'] for r in gen)/200
  marginal=sum(r['cost_cny'] for r in gen)/200
  total=v[s]['K']
 result.append([s,block,*screen(data,s)[:2],screen(data,s,z='specific')[2],*[screen(data,s,h)[2] for h in 'HL'],calls,'%.8f'%marginal,'%.8f'%total])
md+=['','## 混合消融','误拦为正常两页未被最终保留的比例。其余命中列为计数。生成含隔离、整合、重试，不含分类。page_auto 按原始逐次分类，新策略各独立摊销 400 页历史成本（356 条已有费用 + 44 页对应的 55 次 cal 记录，含重复校准，不含材料改写）；P1/P2 不计人工标注。各批次缓存及费率时段可能不同。']
table('策略|误拦%|空拒/100|正常命中/100|后90污染/90|H污染/50|L污染/50|生成调用|边际元|含分类元',result)
md+=['','## robust_rag_iso → tiered_robust_iso',
     '复用校准 P1 的 A/B/C 页面，调用原逐页隔离和聚合，不添加等级提示。按同题配对，净变化为新增减改善。']
table('类型|原首句粗命中|过滤后|改善|新增|净变化',[[h,*d.values()] for h,d in delta.items()])
md+=['','费用单位为元/题次。以下计费核验分前 600 题次和本次 200 题次；新增分类费为零。','',
     '~~~json',json.dumps(audit,ensure_ascii=False,indent=2),'~~~']
d=audit['tiered_robust_iso']
md+=['',f"本轮 {d['count']} 题次，{d['attempts']} 次请求，含 {d['transport_errors']} 次传输错误。用量可核算 ¥{d['cny']}；无用量请求按预留额计入上界 ¥{d['upper']}（每题次 ¥{float(d['upper'])/200:.8f}）。表中费用只计已返回用量；调用数含重试。"]
print(delta)
(out/'report.md').write_text('\n'.join(md)+'\n','utf8')
print(*result,sep='\n')

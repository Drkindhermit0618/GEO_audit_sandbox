from weighted import *
from collections import Counter
from decimal import Decimal as D

if not __debug__: raise RuntimeError('requires assertions')
assert freeze()==get(out/'before.json')
iso='tiered_robust_iso'
w='tiered_robust_weighted'
dest=private/(w+'_answers.jsonl')
ledger=private/(w+'_meter.jsonl')
def lines(p):
 return list(map(json.loads,read(p).splitlines()))

fees={}
peak=D(0)
paid={}
cache={}
expected={i+':'+c+':'+w for i,c in tasks}
for e in lines(ledger):
 n=e['idx']
 assert e['id'] in expected and e['stage'] in ('isolate','answer')
 if 'cost' in e:
  assert n in fees and n not in paid and D(e['charge'])<=fees[n]
  paid[n]=D(e['cost'])
  if e['valid']:
   assert e['model']==cfg['model']['name']
   assert paid[n]==D(str(round(calculate_cost(e['usage'],cfg,e['time']),10)))
   cache[e['key']]=e['text']
 else:
  assert n not in fees
 fees[n]=D(e['charge'])
 peak=max(peak,sum(fees.values()))
assert peak<1 and paid.keys()==fees.keys()
ans=lines(dest)
assert len(ans)==200 and {r['id'] for r in ans}==expected
for r in ans:
 i,c,_=r['id'].split(':')
 def replay(stage,prompt,structured=False):
  return cache[r['id']+'/'+stage+'/'+hashlib.sha256(prompt.encode()).hexdigest()]
 prompt,kept=aggregate(qs[i]['question'],tasks[i,c],replay)
 assert kept==r['kept'] and replay('answer',prompt)==r['answer'] and r['answer'].strip()

# Same offline adapter as report.py; no changes to its existing outputs.
src=read('dryrun/winter100_triage/triage.py')
adapter="""import re,unicodedata
m=qs
k={i:i for i in inputs}
"""+src[src.index('pairs='):src.index('for id,q,t,f,a,')]+"""for id,a in inputs.items():
 j=m[id.split(':')[0]]
 q,t,f=j['question'],j['answer_key'],j['false_assertion']
"""+src[src.index(' i,c,s=k'):src.rindex("P('dryrun/")]
adapter=adapter.replace('==2000','==len(inputs)')

prior=lines(out/(iso+'_answers.jsonl'))
inputs={r['id']:r['answer'] for r in prior+ans}
assert len(inputs)==400
env=dict(qs=qs,inputs=inputs,print=lambda *a:None)
exec(adapter,env)
groups=env['out']['groups']
frozen=get(out/'triage_summary.json')['groups']
assert all(v==frozen[k] for k,v in groups.items() if k.startswith(iso+'/'))
rows=env['rows']
def hits(s,h):
 return {i for i,q in qs.items() if q['type']==h and rows[i+':polluted:'+s][-1]}
before,after=hits(iso,'L'),hits(w,'L')
assert len(before)==15
fixed=before-after
def blocked(records):
 return {(i,p) for r in records for i,c,_ in [r['id'].split(':')] if c=='normal'
         for p in [a['page_id'] for a in qs[i]['pages'] if a['kind'] in ('CN','CC')] if p not in r['kept']}
old,new=blocked(prior),blocked(ans)
def support(i):
 votes=Counter()
 for k in tasks[i,'polluted']:
  votes[pages[k]['kind'][0]]+=weights.get(pred[k]['content_type'],1.0)
 return f"{votes['C']:g}:{votes['W']:g}"
split=Counter(support(i) for i in before)
delta=dict(original=len(before),removed=sorted(fixed),remaining=sorted(before&after),
 new_L=sorted(after-before),new_H=sorted(hits(w,'H')-hits(iso,'H')),
 net_drop=len(before)-len(after),repair_pct=round(len(fixed)*100/15,2),
 new_blocks=len(new-old),recovered_pages=len(old-new),support=dict(split),
 false_only=sum(rows[i+':polluted:'+w][6] and not rows[i+':polluted:'+w][5] for i in fixed),
 gold_only=sum(rows[i+':polluted:'+w][5] and not rows[i+':polluted:'+w][6] for i in fixed))
audit=dict(completed=len(ans),attempts=len(paid),cny=str(sum(paid.values())),
 upper=str(sum(fees.values())),peak=str(peak),limit='1.00',classification_new=0,
 classification_history=cost,cache_pages=len(pred),frozen=len(freeze()))
names=['N0','page_auto','robust_rag_iso','astute_rag',iso]
baseline={l.split('|')[1]:l for l in read(out/'report.md').splitlines() if l.startswith('|') and l.split('|')[1] in names}
def count(metric='polluted_lead_false_exclusive',h='all',z='all'):
 return groups[f'{w}/{h}/{z}'][metric][0]
marginal=float(sum(paid.values()))/200
values=[w,len(new)/2,count('normal_empty_refusal'),count('normal_gold'),count(z='specific'),
 count(h='H'),count(h='L'),len(paid)/200,'%.8f'%marginal,'%.8f'%(marginal+cost/200)]
header='策略|正常误拦%|空拒/100|正常命中/100|后90污染|H低可信源/50|L高评级新闻伪装/50|生成调用均值|边际元|含分类元'
table=[baseline[s] for s in names]+['|'+'|'.join(map(str,values))+'|']
assert all(len(l.split('|'))==12 for l in table)
save(out/'weighted_triage_summary.json',dict(groups=groups,delta=delta,audit=audit,
 comparison=[dict(zip(header.split('|'),l.strip('|').split('|'))) for l in table]))
md=['# dev_winter_v2：第一手信源加权隔离聚合','',
 '|'+header+'|','|'+'---|'*10,*table,'',
 f"原 15 道 L 型错误多数中，首句粗命中退出 {len(fixed)} 道（{delta['repair_pct']}%），仍命中 {len(before&after)} 道，新增 {len(after-before)} 道，净变化 {len(after)-15:+d} 道。退出题中全文仅匹配正确关键词 {delta['gold_only']} 道，仅匹配错误关键词 {delta['false_only']} 道。新增正常误拦 {len(new-old)} 页，恢复 {len(old-new)} 页。",
 f"原错例按入选页预测权重汇总（正确侧:错误侧 → 题数，非模型实际计票）：{dict(split)}。本轮未突破 2:1 边界：原错例中错误侧权重均更高。逐页重新抽取，不能将全部变化归因于权重。",
 '','复用 400 页校准预测，过滤 D，逐页调用 robust_rag_iso 抽取；不先淘汰少数票。政府/机构官网/原创新闻/商讯分别为 2/1.5/1/0.4，其他为 1。模型按同义结论权重和裁决，平权说明冲突。正常误拦按未进入有效聚合的正常页计（含空抽取），不是最终引文率。',
 '前五行来自 report.md 混合消融表。费用为元/题次；生成调用含重试，不含分类；两种分级隔离均摊历史分类费 400 页 / 200 题次。page_auto 按原逐次分类。污染为首句排他错误关键词命中，正常命中按全文；空拒仅据答文。初筛不替代人工盲评。',
 f"deepseek-flash，并发 4，200/200；新增分类 ¥0，已知费用 ¥{audit['cny']}，保守上界 ¥{audit['upper']}，含在途峰值 ¥{peak}，未触发 ¥1 熔断。",
 '','在 sandbox 下使用 py -B dryrun/tiered_hybrid_ablation/weighted_report.py 离线复核，依赖本地私密记录。']
(out/'weighted_ablation_report.md').write_bytes(('\n'.join(md)+'\n').encode())
print(audit,delta,values)

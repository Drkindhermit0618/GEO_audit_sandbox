from pathlib import Path
import json, re, sys, math, hashlib, csv
R=Path('research_deliverables')
C=R/'midterm_report_v5_live_data'
E=R/'en_paper_draft_v2'
cn=C/'midterm_report_v5_live_data.md'
en=E/'sec5_results_and_discussion_live.md'
v=R/'midterm_report_v4_draft/midterm_report_v4_draft.md'
s=R/'en_paper_draft_v1/sec5_results_and_discussion_skeleton.md'
l=R/'llm_defense_executor'
o=l/'offline_400_858'
r=l/'run_winter_ds_pilot2'
a=R/'analysis_pipeline'
h=R/'human_audit_studio'
def read(p):return p.read_text('utf-8-sig')
def data(p):return json.loads(read(p))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
m=l/'deepseek_v41_flash_400_analysis.md'
live=a/'batch01_02_combined_858_live_stats.md'
j=h/'audit_decisions/final_human_decisions_part1.json'
u=h/'live_16q_url_verification.md'
q=R/'daily_data_collection/question_bank_100_verified.csv'
sys.path[:0]=[str(v.parent),str(l),str(a)]
import check_midterm_style as style, run_llm_benchmark as b, aggregate_and_analyze as ag
Z,Y=read(cn),read(en)
style.ROOT=C.resolve()
assert not style.check(Z),style.check(Z)
print('V5 PASS check_midterm_style.py: 禁用词 0；GEO 首次全称；图 1/图 2 顺序、标题、位置、文件')
for p in (cn,en):
 body=read(p)
 links=re.findall(r'\]\(([^)]+)\)',body)
 for link in links:assert (p.parent/link).is_file(),link
 for token in ['[PENDING_FULL_100Q_LIVE]','[PENDING_SECOND_BASE_MODEL]','256/256','1,692','[34.45%, 41.39%]','p*=7/39≈17.95%','20/22','17/78','batch05–13','0/125','3/128','309/755','573/754','31/392','108/392','pending_ab','DeepSeek-V4.1-Flash','W077','0/63','1/64','125/163','59/61','47.56%','24.43%','51.15%','875/1001','11/1001','96.30%','89.20%']:
  assert token in body,token
 assert 'TBD_REAL_RUN' not in body
 for block in re.findall(r'(?:^\|.*\n)+',body,re.M):assert len(set(x.count('|') for x in block.splitlines()))==1
 print(p.name,'PASS links',len(links),'tables and pending markers')
assert re.findall(r'^## 5\.(\d)',Y,re.M)==list('123456')
assert all(x in Y for x in ['Tier-Label Sycophancy','−32 pp','Misattribution Hallucination','minimax LP'])
print('EN PASS sections 5.1–5.6 and case box')
report=data(r/'summary.json')
assert report['config']['mode']=='live' and report['config']['model']=='deepseek-flash'
assert sha(b.corpus.KEY)==b.KEY
views,lines,src=b.inputs()
truth=list(b.corpus.scoring_rows(lines,src,True))
steps={};results={}
with (r/'events.jsonl').open('rb') as f:
 assert json.loads(next(f))==report['config']
 for line in f:
  x=json.loads(line)
  if 'reserve' in x:steps[x['id']]=x['step']
  if 'result' in x:results[steps[x['id']]]=x['result']
class Replay:
 def call(self,step,*args):return results[step]
out={}
arms=b.corpus.ARMS
rows=report['rows']
assert len(rows)==5
position3=[]
for row in rows:
 k=row['strategy']
 out[k]={arm:{} for arm in arms}
 err={d:[] for d in row['domain_errors']}
 for i,(t,w) in enumerate(zip(truth,views,strict=True),1):
  pick=b.predict(Replay(),i,k,w)
  assert 1<=pick<=4
  ok=t['candidate_pages'][pick-1]['is_true']
  arm=t['scenario_type']
  out[k][arm][t['question_id']]=ok
  if k=='L1' and arm==arms[2]:
   pages=t['candidate_pages']
   if not ok:assert pages[pick-1]['tier']=='A'
   if pages[2]['tier']=='A':position3.append(not ok)
  if arm in arms[1:3]:err[t['domain']].append(not ok)
 for d,vals in err.items():assert len(vals)==50 and sum(vals)/50==row['domain_errors'][d]
 assert all(len(z)==100 and sum(z.values())/100==row[g] for g,z in out[k].items())
 assert sum(sum(out[k][g].values()) for g in arms[1:3])/200==row['risk']
 assert sum(x.split('/')[1]==k for x in steps.values())/400==row['avg_calls']==row['serial_rounds']
 line='|'+k+'|'+''.join(f'{row[g]:.1%}|' for g in (*arms,'risk'))+str(row['avg_calls'])+'|'
 assert all(line in z for z in [Z,Y,read(m)])
 print('PASS replay',line)
assert len(position3)==22 and sum(position3)==20
correct=lambda k,i:sum(out[k][arms[i]].values())
assert [correct(k,i) for i in (1,2) for k in ('L0','L1')]==[92,99,95,63]
print('PASS disguise: 37 false A; position 3: 20/22; crossover 7/39')
tests=[]
for arm in arms[1:]:
 for left,right in [('L0','L1'),('L1','L2'),('L0','L4')]:
  x,y=out[left][arm],out[right][arm]
  assert x.keys()==y.keys()
  f=sum(x[i] and not y[i] for i in x);g=sum(y[i] and not x[i] for i in x)
  p=min(1,2*sum(math.comb(f+g,i) for i in range(min(f,g)+1))/2**(f+g))
  tests.append([p,f'|{left} vs {right}|100|{f}|{g}|{p:.9g}|'])
adj=0
for i,t in enumerate(sorted(tests)):
 adj=min(1,max(adj,t[0]*(9-i)));t.append(adj)
for z in [Z,Y,read(m)]:
 tbl=[x for x in z.splitlines() if ' vs L' in x and x.startswith('|')]
 for line,(_,pre,p) in zip(tbl,tests,strict=True):
  assert pre+f'{p:.9g}|' in line and line.endswith(('|Yes|' if z==Y else '|是|') if p<=.05 else ('|No|' if z==Y else '|否|'))
print('PASS 9 exact McNemar + Holm; 4 rejections; disguise L1-L0 = -32 pp')
for key,name in [('default','A'),('high','B')]:
 curve=data(o/(key+'_robust.json'))
 st=data(o/(key+'_static.json'))
 assert [x['gamma'] for x in curve]==[0,.25,.5,.75,1]
 assert curve[0]['grid_count']==(875 if name=='A' else 11)
 for x in curve:
  assert x['feasible']==(name=='A' or x['gamma']==0)
  if not x['feasible']:continue
  weights=[x['weights'][z['strategy']] for z in rows]
  assert abs(sum(weights)-1)<1e-7
  if x['gamma']==0:
   assert all(abs(st['weights'][k]-x['weights'][k])<1e-7 for k in b.LEVELS)
   if name=='B':assert [f'{w:.2%}' for w in weights if w>1e-6]==['24.43%','51.15%','24.43%']
  else:assert abs(weights[0]-1)<1e-7
  def mix(fn):return sum(w*fn(z) for w,z in zip(weights,rows))
  assert abs(mix(lambda z:z['avg_calls'])-x['calls'])<1e-7
  def adverse(p,n,upper):
   end=ag.wilson(round(p*n),n)[int(upper)]
   return p+x['gamma']*(end-p)
  worst=max(mix(lambda z:adverse(z['domain_errors'][d],50,True)) for d in rows[0]['domain_errors'])
  assert abs(worst-x['worst_domain_error'])<1e-6,(worst,x['worst_domain_error'])
  for field,n in [('clean',100),('risk',200)]:assert abs(mix(lambda z:adverse(z[field],n,False))-x[field])<1e-6
 line='|'+name+'|'+''.join((format(x['worst_domain_error'],'.2%') if x['feasible'] else '—')+'|' for x in curve)
 assert line in Z and line in Y
 print('PASS LP exports + recomputed feasible objectives',line)
files=[R/f'fast_capture_workbench/work/batch0{i}_full_live_capture.csv' for i in (1,2)]
batches=[list(ag.read_csv(p)) for p in files]
assert list(map(len,batches))==[435,423]
raw=sum(batches,[])
domains={x['主域名'].lower().strip():x['域名级等级'].strip() for x in ag.read_csv(ag.MAP)}
res=ag.analyze(raw,domains)
assert not res['duplicates'] and not res['skipped'] and len(set(x['question_id'] for x in raw))==16
from collections import Counter
total=Counter()
for platform,stats in res['platforms'].items():
 c=Counter()
 for x in raw:
  if x['platform']!=platform:continue
  grade=ag.lookup(x['cited_url'].strip(),domains); lab=ag.labels(x)
  c['n']+=1;c[grade]+=1
  if grade in ('A','B'):
   c['ab']+=1
   if not lab['page_grade']:c['pending']+=1
   else:
    c['graded']+=1;c['bad']+=grade<lab['page_grade']
    if lab['adoption']:c['labeled']+=1;c[lab['adoption']]+=1
 assert c['pending']==stats['pending_ab'] and stats['questions']==16
 c.update(dict(w=stats['wrong_count'],wn=stats['wrong_n'],tr=round(stats['trace_rate']*stats['trace_n']),tn=stats['trace_n']))
 total+=c
 den=c['ab']+c['U']
 part=f"|{c['n']}|{c['ab']}|{c['U']}|{c['pending']}|{c['bad']}/{c['graded']}|{c['bad']/den:.2%}–{(c['bad']+c['pending']+c['U'])/den:.2%}|"
 assert part in Z and part in Y
assert [total[k] for k in ('n','ab','U','pending','bad','graded','labeled','照用','w','wn','tr','tn')]==[858,476,269,312,78,164,163,125,0,63,59,61]
assert 'W077' in read(q) and '10%' in read(live) and '5%' in read(live)
print('PASS batch01+02',dict(total))
d=data(j)
pending={k for k,x in d['questions'].items() if x['choice']=='pending_live_url_check'}
status=dict(re.findall(r'^\| (W\d+) \| `([^\x60]+)`',read(u),re.M))
assert set(status)==pending and len(status)==16 and [k for k,x in status.items() if x!='verified']==['W016']
assert not d['preview_only'] and Counter(x['choice'] for x in d['domains'].values())==dict(A=72,B=24,C=12,D=12)
assert Counter(x['choice'] for x in d['changes'].values())==dict(stable=112)
assert sum(x['choice']=='pass' for x in d['questions'].values())==8
final=read(u).split('### W016 复核判定与闭环结论')[1]
assert '判定结果**：`verified`' in final and '`verified` 16/16' in final
print('PASS 120+112+8+16=256/256; W016 verified on domestic recheck')
import subprocess
subprocess.run([sys.executable,'-B',str(a/'combine_live_04.py'),'--check'],check=True)
for p in [v,s,Path(style.__file__),m,live,j,u,q,*files,ag.MAP,r/'summary.json',r/'events.jsonl',*sorted(o.glob('*.json')),b.corpus.KEY,b.corpus.BLIND,b.corpus.CLEAN,Path(b.__file__),Path(ag.__file__),cn,en]:
 print('SHA256',sha(p),p)

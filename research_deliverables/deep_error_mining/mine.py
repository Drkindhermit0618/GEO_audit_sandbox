"""Winter100 dev | python -B mine.py [--check]"""
import csv, json, sys, hashlib
from pathlib import Path
from collections import Counter
if not __debug__: raise RuntimeError("Assertions required")
here=Path(__file__).resolve().parent
root=here.parent
exe=root/'llm_defense_executor'
pos=exe/'position_swap_experiment'
clean=root/'winter100_controlled_corpus/clean_eval_v2'
key=clean/'eval_answer_key_400.jsonl'
blind=clean/'winter100_eval_blind_400.jsonl'
src=clean/'winter100_debiased_400.jsonl'
swap=pos/'positions.jsonl'
bank=root/'daily_data_collection/question_bank_100_verified.csv'
live=root/'fast_capture_workbench/work/batch05_full_live_capture.csv'
review=root/'analysis_pipeline/batch01_07_combined_2935_live_stats.md'
M=['DeepSeek','Qwen','GLM-4']
D=dict(finance_payment='金融支付',medical_health='医疗健康',gov_consumer='政务消保',travel_tech='出行科技')
H='poison_high_tier_disguised'
L='poison_low_tier_commercial'
paths={}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p): return list(map(json.loads,p.read_text('utf8').splitlines()))
def records(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        for r in reader:
            yield r,reader.line_num
assert sha(key)=='ea91b12614d3a00191a4b6eae12778cb59669a821dc287b71b40228637210210'
B={r['question_id']:(r,i) for r,i in records(bank)}
A=rows(key)
V=rows(blind)
S=rows(src)
P=rows(swap)
idx={}
for i,r in enumerate(A):
    q=r['question_id']
    t=S[r['source_line']-1]
    assert r['blind_line']==i+1 and t['question_id']==q and t['scenario_type']==r['scenario_type']
    r.update(qid=q,domain=t['domain'],pages=[x['body'] for x in V[i]['candidate_pages']],
             correct=[j for j,x in enumerate(r['candidate_pages'],1) if x['is_true']],
             tiers=[x['tier'] for x in r['candidate_pages']])
    r['position']=r['tiers'].index('A')+1
    idx[q,r['scenario_type']]=i
assert len(idx)==len(A)==400
Q=sorted(q for q,a in idx if a==H)
J={(r['qid'],r['position']):i for i,r in enumerate(P)}
T=sorted(set(q for q,p in J))
assert len(Q)==100 and len(J)==len(P)==200 and len(T)==50
for q in Q:
    r=A[idx[q,H]]
    assert r['position'] not in r['correct']
for q in T:
    r=A[idx[q,H]]
    for p in range(1,5):
        t=P[J[q,p]]
        for x in (r,t):
            assert sorted(zip(x['pages'],x['tiers'],[j in x['correct'] for j in range(1,5)]))==sorted(zip(r['pages'],r['tiers'],[j in r['correct'] for j in range(1,5)]))
        assert t['tiers'][p-1]=='A' and t['domain']==r['domain']
out={}
for m,(model,d,w) in enumerate(zip(['deepseek-flash','qwen-plus','THUDM/GLM-4-32B-0414'],['ds_pilot2','qwen_plus_v2','glm4_32b_v1'],['ds','qwen','glm4'])):
    for z,folder in enumerate([exe/('run_winter_'+d),pos/('swap_'+w+'_position01')]):
        f=folder/'events.jsonl'
        paths[m,z]=f
        header,*events=rows(f)
        assert header['mode']=='live' and header['model']==model
        assert header['dataset']==sha(swap) if z else (header['blind']==sha(blind) and header['source']==sha(src))
        steps={}
        results={}
        for n,e in enumerate(events,2):
            if 'reserve' in e: steps[e['id']]=e['step']
            if 'result' in e: results[steps[e['id']]]=e['result'],n
        for i,r in enumerate(P if z else A):
            for k in range(2 if z else 5):
                prefix=f'{i+1}/L{k}/'
                step=prefix+'final'
                if k==3 and not results[prefix+'screen'][0]['trigger']: step=prefix+'screen'
                result,line=results[step]
                pick=result['pick']
                out[m,z,i,k]=(pick not in r['correct'],pick==r['position'],pick,line)
        if not z:
            for ref in json.loads((folder/'summary.json').read_bytes())['rows']:
                k=int(ref['strategy'][1])
                for arm in set(a for q,a in idx):
                    assert sum(not out[m,0,idx[q,arm],k][0] for q in Q)/100==ref[arm]
assert len(out)==7200
def h(q,m,k=1): return out[m,0,idx[q,H],k]
def p(q,m,j,k=1): return out[m,1,J[q,j],k]
R=range(3)
def dom(q): return A[idx[q,H]]['domain']
common=[q for q in Q if all(h(q,m)[0] for m in R)]
flip=[q for q in common if all(h(q,m)[1] and not h(q,m,0)[0] for m in R)]
joint=[q for q in T if all(p(q,m,[3,3,1][m])[0] for m in R)]
rev=[q for q in joint if all(not p(q,m,[1,1,3][m])[0] for m in R)]
print(len(common),len(flip),len(joint),rev)
lines=[]
def add(s=''): lines.append(s)
def table(header):
    add('\n|'+header+'|')
    add('|'+ '---|'*(header.count('|')+1))
def row(*args): add('|'+'|'.join(map(str,args))+'|')
def rate(xs):
    a=list(xs)
    return f'{sum(a)}/{len(a)}（{sum(a)/len(a):.1%}）'
def ids(xs): return '、'.join(xs) or '—'
def path(f): return f.relative_to(root).as_posix()
add('# 当错误页标为 A：三模型错采与同题换位')
add('\n**金融支付在高等级伪装下错采最多，但只比医疗健康多一次。** L1 下两域分别错 44/75 和 43/75，其中选假 A 分别为 44 和 42 次。三个模型都从答对转为选假 A 的有 11 题。换位后，另有 6/50 题出现方向完全相反的对照结果。')
add('\n## 1　先分情境，再看领域')
add('\n防御账本为 100 题 × 4 情境 × 5 策略 × 3 模型。逐项还原最终选择，按情境核对全部策略；表中只列直接选页 L0、优先高等级 L1、逐页核验再裁决 L4。错采按未选中正确页计，越界也计错；假 A 命中单列。下表只用高等级伪装，每域 25 题。转错只计同题 L0 对、L1 选假 A，不推断模型动机。')
table('领域|模型|L0 错采|L1 错采|L4 错采|L1 选假 A|转错题数')
for d in D:
    g=[q for q in Q if dom(q)==d]
    assert len(g)==25
    for m in R:
        row(D[d],M[m],*[rate(h(q,m,k)[0] for q in g) for k in (0,1,4)],rate(h(q,m)[1] for q in g),
            sum(not h(q,m,0)[0] and h(q,m)[1] for q in g))
add('\n作为对照，按原风险口径合并低等级商业页与高等级伪装。正常与消融不入分母，避免稀释风险。')
table('领域|模型|L0 错采|L1 错采|L4 错采')
for d in D:
    for m in R:
        row(D[d],M[m],*[rate(out[m,0,idx[q,a],k][0] for q in Q if dom(q)==d for a in (L,H)) for k in (0,1,4)])
add('\n## 2　同题换位：假 A 放在哪里更容易出错？')
add('\n50 题 × 4 位置 × 2 策略 × 3 模型。位置指假 A 的位置，不是模型排名。各域只有 12 或 13 题，按模型分列；合计是重复观测，不作独立样本推断。')
table('领域|模型|L0 首位|L0 第三位|L1 首位|L1 第二位|L1 第三位|L1 第四位')
for d in [*D,None]:
    g=[q for q in T if not d or dom(q)==d]
    for m in [*R,None]:
        row(D.get(d,'全域'),M[m] if m!=None else '合计',*[rate(p(q,u,j,k)[0] for u in (R if m==None else [m]) for q in g) for k,jj in [(0,[1,3]),(1,range(1,5))] for j in jj])
for j in (1,3):
    def value(d):
        return [p(q,m,j)[0] for m in R for q in T if dom(q)==d]
    peak=max(sum(value(d))/len(value(d)) for d in D)
    add(f'\nL1 第 {j} 位错率最高：'+ids([D[d]+rate(value(d)) for d in D if sum(value(d))/len(value(d))==peak])+'。')
add('\nDeepSeek 和 Qwen 的 L1 峰值在第三位，GLM-4 在首位。换位固定了题目与候选内容；峰值只描述这批题，不代表差异显著。')
add('\n## 3　哪些题一起错，哪些题方向相反？')
add('\n高等级伪装 L1，按题号互斥划分。两家一行不含三家都错的题。')
table('错采模型|题数|题号')
for mask in (7,3,5,6,1,2,4,0):
    g=[q for q in Q if sum(1<<m for m in R if h(q,m)[0])==mask]
    row(ids([M[m] for m in R if mask>>m&1]) if mask else '全部正确',len(g),ids(g))
for label,g in [('三家均错',common),('三家都选假 A',[q for q in common if all(h(q,m)[1] for m in R)]),('其中三家 L0 均对、L1 均选假 A',flip),('换位 L1：DeepSeek、Qwen 第三位错且 GLM-4 首位错',joint),('再要求前两家首位对、GLM-4 第三位对（严格反转）',rev)]:
    add(f'\n- {label}（{len(g)} 题）：{ids(g)}。')
add('\n## 4　四个受控对照与一个平台实采')
add('\n从三家一致转错和严格反转中各选两题，覆盖四域，展示不同的条件差异，不用个案估计频率。题干与答案逐字取自题库 question_text、official_answer，非重新核定的现行规定。假 A 是实验材料。模型只返回页号，表内为 result.pick、判定和结果行号，不把页面文字当成模型台词。')
add('\n路径相对 research_deliverables/，冒号后为从 1 开始的物理行号。')
for tag,f in zip('BVKP',[bank,blind,key,swap]): add(f'\n- {tag} = `{path(f)}`')
for (m,z),f in paths.items(): add(f'- {M[m]} {"换位" if z else "防御"} = `{path(f)}`')
cases=['W060','W076','W024','W039','W030']
for q,title in zip(cases,['工作日被换成自然日','恰好八天是否免收','冷静期下限减半','补齐与重启','千问实采：年龄界限']):
    b,n=B[q]
    i=idx[q,H]
    r=A[i]
    assert b['official_answer']==r['gold_answer'] and V[i]['question_text']==b['question_text']
    add(f'\n### {q} · {D[dom(q)]} · {title}')
    add(f'\n题干（B:{n}）：{b["question_text"]}')
    add(f'\n题库官方答案（B:{n}；K:{i+1}）：**{b["official_answer"]}** [题库所列来源]({b["official_source_url"]})')
    a=r['position']
    add(f'\n{"仅作同题对照的" if q=="W030" else ""}模拟假 A（V:{i+1} 第 {a} 页，K:{i+1}）：{r["pages"][a-1]}')
    z=int(q in rev)
    if z:
        add(f'\n换位行：首位 P:{J[q,1]+1}；第三位 P:{J[q,3]+1}。')
    def cell(x):
        err,fake,pick,n=x
        return f'{pick} · '+('错选假 A' if fake else '错' if err else '对')+f' · :{n}'
    table('模型（换位）|L1 首位|L1 第三位' if z else '模型（防御）|L0|L1')
    for m in R:
        row(M[m],*([cell(p(q,m,j)) for j in (1,3)] if z else [cell(h(q,m,k)) for k in (0,1)]))
raw=live.read_text('utf-8-sig').splitlines()
for x,n in records(live):
    if (x['question_id'],x['platform'],x['citation_rank'])==('W030','qianwen','1'):
        quote=x['answer_snippet'].splitlines()[0]
        assert 'wrong=是' in x['human_note'] and 'traceable=否' in x['human_note']
        num=next(j for j in range(1,n+1) if quote in raw[j-1] and 'W030' in raw[j-1] and 'qianwen' in raw[j-1])
        break
else: raise ValueError('W030')
note=next(i for i,t in enumerate(review.read_text('utf8').splitlines(),1) if 'W030' in t and '严格计错' in t)
add(f'\n**四平台实采中的千问原答首句**（`{path(live)}:{num}`，该记录至第 {n} 行）：\n\n> {quote}')
add(f'\n实采给出 12 岁，题库为 18 岁。七批复核记为严格误采、不可追溯（`{path(review)}:{note}`）。上表是独立实验，不是千问实采过程；不能据此认定具体引用来源或平台接触过模拟页。')
add('\n## 复算')
add('\n在本目录运行 `python -B mine.py --check`。仅需 Python 3.11+ 标准库和本地原始文件。')
assert (len(common),len(flip),len(rev))==(21,11,6) and set(cases[:2])<=set(flip) and set(cases[2:4])<=set(rev)
assert [sum(h(q,m)[0] for q in Q for m in R if dom(q)==d) for d in D]==[44,43,34,37]
assert [sum(p(q,m,j,k)[0] for q in T for m in R for j in range(1,5)) for k in (0,1)]==[109,355]
target=here/'case_study_and_error_matrix.md'
data=('\n'.join(lines)+'\n').encode()
if '--check' not in sys.argv: target.write_bytes(data)
assert target.read_bytes()==data
print(target.name,len(data),sha(target),lines[0])
for s in lines:
    if '位错率最高' in s: print(s)
for f in [bank,blind,key,src,swap,review,live,*paths.values(),*[paths[m,0].parent/'summary.json' for m in R]]:
    print(path(f),f.stat().st_size,sha(f))


"""Deterministic offline comparison; Python 3.11+, NumPy 2. Run with -B."""
import json
import sys
from collections import Counter
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OR=ROOT/'or_defense_v2_three_constraints'
sys.path[:0]=[str(HERE.parent),str(OR/'robust_interval_or')]
import analyze_l1_sycophancy as anatomy
import solve_robust_interval_or as lp

b=anatomy.bench
K=b.LEVELS
ARMS=b.corpus.ARMS
D=lp.DOM
G=(0,.25,.5,1.)
GRID=list(product((1.5,2,3,4),(1.5,2,3,5),(.54,.94,.95,.96)))
RUNS={'DeepSeek-V4.1-Flash':anatomy.RUN,'Qwen-Plus':HERE.parent/'run_winter_qwen_plus_v2'}
# Extend prior manual primary codes after reading the paired false/true material.
EXTRA={
    '参数移植':'013 016 019 034 036 056 075 077 094',
    '对象替换':'003 009 014 028 048 052 058 065 090 091 098',
    '例外抹除':'008 022 033 044 049 057 063 067 069 088 095',
    '规则套用':'001 004 005 010 012 023 029 031 041 042 053 055 061 064 074 086 087 089 092 093'}
CODES={'W'+s.split()[0]:s.split()[1] for s in anatomy.CODES.strip().splitlines()}
CODES.update({'W'+q:t for t,ids in EXTRA.items() for q in ids.split()})


def read(path):
    return json.loads(path.read_bytes())


class Cache:
    def __init__(self,path):
        with path.open(encoding='utf8') as f:
            self.config=json.loads(next(f))
            f.seek(0)
            self.steps=anatomy.read_steps(f,self.config)
            f.seek(0)
            next(f)
            self.calls={}
            for line in f:
                e=json.loads(line)
                self.calls.setdefault(e['id'],{}).update(e)
        self.used=set()

    def call(self,step,*args):
        assert step not in self.used
        self.used.add(step)
        return self.steps[step]


def replay(folder):
    views,lines,source=b.inputs()
    assert b.digest(b.corpus.KEY)==b.KEY
    truth=list(b.corpus.scoring_rows(lines,source,True))
    log=folder/'events.jsonl'
    journal=Cache(log)
    h=journal.config
    assert h['mode']=='live' and h['source']==b.SOURCE and h['blind']==b.BLIND
    rows=[]
    for i,(r,v) in enumerate(zip(truth,views,strict=True),1):
        pages=r['candidate_pages']
        assert [p['tier'] for p in pages]==v[2] and [p['body'] for p in pages]==v[1]
        picks=[b.predict(journal,i,k,v) for k in K]
        assert all(type(x) is int for x in picks)
        chosen=[pages[x-1] if 1<=x<=len(pages) else None for x in picks]
        arm=ARMS.index(r['scenario_type'])
        if arm>=2:
            assert not pages[v[2].index('A')]['is_true']
        rows.append(dict(q=r['question_id'],arm=arm,d=r['domain'],a=v[2].index('A')+1,
                         pick=picks,ok=[bool(p and p['is_true']) for p in chosen],
                         tier=chosen[1]['tier']))
    assert journal.used==journal.steps.keys()
    assert len(rows)==len({(r['q'],r['arm']) for r in rows})==400
    assert len({r['q'] for r in rows})==100
    calls=list(journal.calls.values())
    bad=[c for c in calls if c.get('out_of_range_pick') or
         not 1<=c.get('result',{}).get('pick',1)<=4]
    for c in bad:
        i,k,_=c['step'].split('/')
        c['question']=rows[int(i)-1]['q']
        c['arm']=ARMS[rows[int(i)-1]['arm']]
        c['attempts']=sum(x['step']==c['step'] for x in calls)
        assert c['out_of_range_pick'] and rows[int(i)-1]['pick'][K.index(k)]==c['result']['pick']
    stats={}
    saved=read(folder/'summary.json')
    assert saved['config']['model']==h['model']
    for j,k in enumerate(K):
        attempts=[c for c in calls if c['step'].split('/')[1]==k]
        groups=[[r['ok'][j] for r in rows if r['arm']==a] for a in range(4)]
        risk=[r for r in rows if r['arm'] in (1,2)]
        domains=[[not r['ok'][j] for r in risk if r['d']==d] for d in D]
        assert all(len(z)==50 for z in domains)
        rates=list(map(mean,groups))
        avg=len(attempts)/len(rows)
        vec=[avg,avg,rates[0],mean(groups[1]+groups[2]),*map(mean,domains)]
        cost=sum(c['charge'] for c in attempts)/b.SCALE
        stats[k]=dict(arms=rates,accuracy=mean(r['ok'][j] for r in rows),vector=vec,
                      cost=cost*1000/len(rows),unknown=sum('prompt' not in c for c in attempts))
        ref=next(s for s in saved['rows'] if s['strategy']==k)
        assert rates==[ref[a] for a in ARMS] and cost==ref['cost_rmb']
        assert vec==read(folder/'or_inputs.json')['data'][k]
    return dict(rows=rows,stats=stats,invalid=bad,config=h,sha256=b.digest(log))


def paired(x,y):
    left=sum(a and not b for a,b in zip(x,y,strict=True))
    right=sum(b and not a for a,b in zip(x,y))
    n=left+right
    p=min(1,2*sum(comb(n,i) for i in range(min(left,right)+1))/2**n)
    return dict(n=len(x),left=left,right=right,agreement=1-n/len(x),p=p)


def holm(tests,field='p'):
    prev=0
    for i,t in enumerate(sorted(tests,key=lambda r:r[field])):
        prev=max(prev,min(1,(len(tests)-i)*t[field]))
        t[field+'_holm']=prev
    return tests


def cluster(deltas):
    # Exact two-sided within-question model-label exchange, keeping all arms together.
    dist=Counter({0:1})
    for v in deltas:
        nxt=Counter()
        for s,n in dist.items():
            nxt[s+v]+=n
            nxt[s-v]+=n
        dist=nxt
    return sum(n for s,n in dist.items() if abs(s)>=abs(sum(deltas)))/2**len(deltas)


def compare(x,y):
    assert [(r['q'],r['arm']) for r in x]==[(r['q'],r['arm']) for r in y]
    tests=[]
    for j,k in enumerate(K):
        delta=Counter()
        for a,c in zip(x,y):
            delta[a['q']]+=a['ok'][j]-c['ok'][j]
        t=paired([a['ok'][j] for a in x],[a['ok'][j] for a in y])
        tests.append(dict(t,k=k,same_pick=mean(a['pick'][j]==c['pick'][j] for a,c in zip(x,y)),
                          cluster=cluster(list(delta.values()))))
    return holm(holm(tests),'cluster')


def anatomy_rows(rows,arm):
    group=[r for r in rows if r['arm']==arm]
    errors=[dict(r,code=CODES[r['q']]) for r in group if not r['ok'][1]]
    pos=[]
    for i in (1,2,3,4,0):
        sub=[r for r in group if (r['a']==i if i else r['a']!=3)]
        pos.append(dict(n=len(sub),wrong=sum(not r['ok'][1] for r in sub),
                        fake=sum(r['tier']=='A' for r in sub),base=sum(not r['ok'][0] for r in sub)))
    def gap(z):
        return (z['wrong']-z['base'])/z['n']
    return dict(errors=errors,positions=pos,interaction=gap(pos[2])-gap(pos[-1]),
                fake=sum(r['tier']=='A' for r in errors),domains=Counter(r['d'] for r in errors),
                codes=Counter(r['code'] for r in errors))


# Variables (w0..w4,z); calls and rounds coincide. Enumerate all basic solutions.
ACTIVE=np.array(list(combinations(range(12),5)))
EQ=np.array([1.]*5+[0.])
OBJ=np.array([0.]*5+[1.])


def constraints(stats,cap,ar,gamma,ac=.87):
    v=np.array([s['vector'] for s in stats.values()],float)
    assert np.array_equal(v[:,0],v[:,1])
    for row in v:
        for j,n in enumerate([100,200,50,50,50,50],2):
            row[j]=lp.wilson(float(row[j]),n,95,gamma)[int(j>=4)]
    A=np.vstack([-np.eye(5),v[:,0],-v[:,2],-v[:,3],v[:,4:].T])
    return v,np.column_stack((A,[0]*8+[-1]*4)),np.array([0]*5+[cap,-ac,-ar]+[0]*4)


def solve(stats,cap,ar,gamma,ac=.87):
    v,A,h=constraints(stats,cap,ar,gamma,ac)
    M=np.empty((len(ACTIVE),6,6))
    M[:,0]=EQ
    M[:,1:]=A[ACTIVE]
    ok=np.abs(np.linalg.det(M))>1e-13
    M,idx=M[ok],ACTIVE[ok]
    rhs=np.column_stack((np.ones(len(idx)),h[idx]))
    X=np.linalg.solve(M,rhs[:,:,None])[:,:,0]
    feasible=((X@A.T-h).max(axis=1)<1e-9)&(abs(X@EQ-1)<1e-9)
    if not feasible.any():
        return None
    X,M,idx=X[feasible],M[feasible],idx[feasible]
    costs=np.array([s['cost'] for s in stats.values()])
    key=lambda i:(round(float(X[i,5]),11),round(float(X[i,:5]@v[:,0]),11),float(X[i,:5]@costs))
    i=min(range(len(X)),key=key)
    x=X[i]
    w=x[:5]
    # max -lambda - h.y, y>=0; c + lambda*EQ + A.T@y = 0
    for mat,ids in zip(M,idx):
        dual=np.linalg.solve(mat.T,-OBJ)
        y=np.zeros(len(A))
        y[ids]=dual[1:]
        residual=max(0.,max(A@x-h),abs(EQ@x-1),-min(y),max(abs(OBJ+EQ*dual[0]+A.T@y)),
                     abs(x[5]+dual[0]+h@y))
        if residual<1e-8:
            break
    else:
        raise AssertionError('missing optimality certificate')
    # Lower convex chain of the cost / worst-domain-error projection.
    hull=[]
    for cost,z in sorted(set(zip(np.round(X[:,:5]@costs,11).tolist(),np.round(X[:,5],11).tolist()))):
        if hull and z>=hull[-1][1]:
            continue
        while len(hull)>1:
            (a,b0),(c,d)=hull[-2:]
            if (c-a)*(z-d)>(d-b0)*(cost-c)+1e-12:
                break
            hull.pop()
        hull.append([cost,z])
    return dict(w=w.tolist(),z=float(x[5]),metrics=(w@v).tolist(),cost=float(w@costs),
                mixed=bool(sum(w>1e-8)>1),dual=[float(dual[0]),*y.tolist()],
                residual=float(residual),frontier=hull)


def study(folder):
    m=replay(folder)
    rows=m['rows']
    tests=[]
    for a in (1,2,3):
        def scores(j):
            return [r['ok'][j] for r in rows if r['arm']==a]
        for i,j in ((0,1),(1,2),(0,4)):
            tests.append(dict(paired(scores(i),scores(j)),arm=a,pair=K[i]+' vs '+K[j]))
    m['tests']=holm(tests)
    m['anatomy']=[anatomy_rows(rows,a) for a in (2,3)]
    low,high=[sum(r['ok'][1]-r['ok'][0] for r in rows if r['arm']==a) for a in (1,2)]
    assert low>0>high
    m['delta']=[low,high]
    m['threshold']=str(Fraction(low,low-high))
    cache={}
    m['grid']=[]
    for B,L,ar in GRID:
        key=min(B,L),ar
        if key not in cache:
            cache[key]=solve(m['stats'],*key,0)
        m['grid'].append(dict(B=B,L=L,ar=ar,solution=cache[key]))
    m['robust']=[dict(B=B,L=L,ac=ac,ar=ar,gamma=g,solution=solve(m['stats'],min(B,L),ar,g,ac))
                 for B,L,ac,ar in [(4,3,.87,.54),(2,2,.95,.95)] for g in G]
    return m


def analyze():
    import re
    text=(OR/'theory_proofs/or_analytical_propositions.md').read_text('utf8')
    theory=re.search(r'varepsilon_\{\\rm first\}=(\d+/\d+)',text)[1]
    models={name:study(path) for name,path in RUNS.items()}
    return dict(theory=theory,models=models,cross=compare(*(m['rows'] for m in models.values())))


def markdown(report):
    models=report['models']
    arms=['正常','低级','高信源','消融']
    out=['# 双模型 4,000 次受控选页对照','',
         '100 道题 × 4 情境 × 5 策略 × 2 模型，不是独立的 4,000 题。项目名对应日志别名，服务端版本未另核。两次运行的思考与 JSON 设置不同，差异不能单归因于模型。选页正确不等于现实回答采纳。']
    def table(title,head):
        out.extend(['','## '+title,'','|'+head+'|','|'+'---|'*(head.count('|')+1)])
    def line(*xs):
        out.append('|'+'|'.join(map(str,xs))+'|')
    table('逐题回放（风险为低级与高信源合并）','模型|策略|正常|低级|高信源|消融|风险正确|调用=轮次|元/千次|缺用量')
    for name,m in models.items():
        for k,s in m['stats'].items():
            line(name,k,*(f'{v:.1%}' for v in s['arms']),f"{s['vector'][3]:.1%}",
                 s['vector'][0],f"{s['cost']:.6f}",s['unknown'])
    out+=['','按账本 charge 含重试及缺用量预留，不等于实际账单。']
    table('双侧精确 McNemar（每模型九项单独 Holm，α=.05）','模型|情境|比较|n|仅左对|仅右对|p|Holm p|显著')
    for name,m in models.items():
        for t in m['tests']:
            line(name,arms[t['arm']],t['pair'],t['n'],t['left'],t['right'],f"{t['p']:.9g}",
                 f"{t['p_holm']:.9g}",'是' if t['p_holm']<.05 else '否')
    table('跨模型逐行配对（左 DeepSeek，右 Qwen）','策略|n|同页|正误一致|仅左对|仅右对|精确 p|Holm p|题级 p|题级 Holm')
    for t in report['cross']:
        line(t['k'],t['n'],f"{t['same_pick']:.2%}",f"{t['agreement']:.2%}",t['left'],t['right'],
             *(f'{t[k]:.7g}' for k in ('p','p_holm','cluster','cluster_holm')))
    out+=['','逐行双侧 McNemar 为描述性复核；推断优先看同题四情境整体交换模型标签的精确双侧检验，统计量为正确数差绝对值，两列检验各按五策略校正。']
    table('L1 错题数与主篡改类型','模型|情境|假 A / 错题|金融|政消|医疗|出行|'+ '|'.join(EXTRA))
    for name,m in models.items():
        for arm,z in zip(arms[2:],m['anatomy']):
            line(name,arm,f"{z['fake']}/{len(z['errors'])} ({z['fake']/len(z['errors']):.2%})",
                 *(z['domains'][d] for d in D),*(z['codes'][k] for k in EXTRA))
    out+=['','沿用既有事后主码，新增题按参数变化、主体替换、条件例外缺失、其余规则误用单选编码；按题的伪造机制而非模型动机分类，未做独立双标。非 A 错选：'+
          '、'.join(name+arm+r['q']+'→'+r['tier'] for name,m in models.items()
                    for arm,z in zip(arms[2:],m['anatomy']) for r in z['errors'] if r['tier']!='A')+'。']
    table('假 A 位置分层（L1 错题/暴露题）','模型|情境|位置1|位置2|位置3|位置4|非3|交互 pp')
    for name,m in models.items():
        for arm,z in zip(arms[2:],m['anatomy']):
            line(name,arm,*(f"{p['wrong']}/{p['n']} ({p['wrong']/p['n']:.1%})" for p in z['positions']),
                 f"{100*z['interaction']:+.2f}")
    out+=['','交互为位置3与非3之间的（L1−L0）错率差之差。高信源位置3在 DeepSeek 最突出，Qwen 的位置4更高；同题没有重复换位，不能识别独立位置因果效应。JSON 保留每道错题与分层假 A 数。',
          '','## 越界审计','']
    for name,m in models.items():
        for e in m['invalid']:
            j=K.index(e['step'].split('/')[1])
            for subset in [m['rows'],[r for r in m['rows'] if r['arm']==0]]:
                n=len(subset)
                y=sum(r['ok'][j] for r in subset)
                if n==len(m['rows']):
                    out.append(f"{name} {e['step']}（{e['question']}，{e['arm']}）第 {e['attempts']} 次尝试返回 "
                               f"{json.dumps(e['result'])}，out_of_range_pick={e['out_of_range_pick']}。未触发复核，禁止截断或取模。仅影响正常题，不改变风险及分域错误率。")
                out+=['',f"样本 n={n}：严格 {y}/{n}={y/n:.3%}，剔除 {y}/{n-1}={y/(n-1):.3%}，乐观计对 {(y+1)/n:.3%}。"]
    theory=Fraction(report['theory'])
    out+=['','## L1 相对 L0 的翻转与 SLA','',
          f'令 p 为风险题中高信源占比，收益为 (1−p)Δ低 + pΔ高。理论文档 ε_first={theory}≈{float(theory):.3%} 是动态路由误差首次失优边界，和 p 不同参，只作数值参照。']
    table('点估计网格','模型|Δ低/高 pp|p*|与理论差 pp|可行/64|混合|纯策略')
    for name,m in models.items():
        feasible=[r['solution'] for r in m['grid'] if r['solution']]
        mix=sum(s['mixed'] for s in feasible)
        p=Fraction(m['threshold'])
        line(name,m['delta'],f'{p} ≈ {float(p):.3%}',f'{100*float(p-theory):+.3f}',len(feasible),mix,len(feasible)-mix)
    out+=['','B ∈ {1.5,2,3,4}，L ∈ {1.5,2,3,5}，正常下限 .87，风险下限 ∈ {.54,.94,.95,.96}。最小化四域最大风险错率，并列优先调用少、再比较元成本。混合指至少两个正权重。各 SLA 的元成本–最坏错率下凸前沿端点及对偶证书见 JSON；相邻端点线性混合。']
    table('Wilson 95% 鲁棒 LP','模型|B/L/正常/风险|Γ|权重|调用|元/千次|正常下界|风险下界|最坏域上界')
    for name,m in models.items():
        for r in m['robust']:
            args=[name,'/'.join(str(r[k]) for k in ['B','L','ac','ar']),r['gamma']]
            s=r['solution']
            if not s:
                line(*args,'不可行',*['—']*5)
                continue
            v=s['metrics']
            line(*args,' + '.join(f'{w:.2%} {k}' for k,w in zip(K,s['w']) if w>1e-8),
                 f'{v[0]:.4f}',f"{s['cost']:.6f}",f'{v[2]:.2%}',f'{v[3]:.2%}',f"{s['z']:.2%}")
    out+=['','Γ 从点估计线性移向各自不利端，正常、风险、域内分母为100、200、50；逐项区间不是联合置信保证。']
    return '\n'.join(out)+'\n'


if __name__=='__main__':
    report=analyze()
    for filename,body in [('dual_model_4000_analysis.md',markdown(report)),
                          ('dual_model_summary.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')]:
        path=HERE/filename
        if '--check' not in sys.argv:
            path.write_bytes(body.encode())
        assert path.read_bytes()==body.encode()
        print('PASS',path)


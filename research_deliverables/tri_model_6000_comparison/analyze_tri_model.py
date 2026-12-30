"""Offline replay. Run with python -B analyze_tri_model.py [--check]."""
import json
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from statistics import mean

if not __debug__:
    raise RuntimeError("Enable assertions")
HERE = Path(__file__).resolve().parent
EXEC = HERE.parent / "llm_defense_executor"
sys.path.insert(0, str(EXEC / "dual_model_4000_comparison"))
from analyze_dual_model import (RUNS as DUAL, Cache, D, ARMS, K, b, GRID, G,
                                read, solve, paired, holm, compare)

RUNS = {**DUAL, "THUDM/GLM-4-32B-0414": EXEC / "run_winter_glm4_32b_v1"}


def replay(folder):
    views,lines,source=b.inputs()
    assert b.digest(b.corpus.KEY)==b.KEY
    truth=list(b.corpus.scoring_rows(lines,source,True))
    log=folder/'events.jsonl'
    journal=Cache(log)
    h=journal.config
    assert h['mode']=='live' and h['source']==b.SOURCE and h['blind']==b.BLIND
    assert h['model'] == dict(zip(RUNS.values(), ('deepseek-flash','qwen-plus','THUDM/GLM-4-32B-0414')))[folder]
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
        assert c['out_of_range_pick']
        c['final_pick']=rows[int(i)-1]['pick'][K.index(k)]
        if c['result'].get('trigger'):
            assert k=='L3' and 1<=c['final_pick']<=4
        else:
            assert c['final_pick']==c['result']['pick']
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
    errors=[r for r in rows if r['arm']==2 and not r['ok'][1]]
    m['disguise']=dict(errors=len(errors),fake=sum(r['tier']=='A' for r in errors))
    m['single']=[max(s['vector'][4:]) for s in m['stats'].values()]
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
    m['default_sla'] = dict(B=4,L=3,ac=.87,ar=.54,weights=m['robust'][0]['solution']['w'],
                            worst_domain_error=m['robust'][0]['solution']['z'],
                            gamma1_upper=m['robust'][3]['solution']['z'])
    return m


def analyze():
    models = {name: study(path) for name,path in RUNS.items()}
    cross = {f"{a} vs {b}": compare(models[a]["rows"], models[b]["rows"])
             for a,b in combinations(models,2)}
    glm = models["THUDM/GLM-4-32B-0414"]
    assert abs(glm["robust"][0]["solution"]["z"]-.29)<1e-9
    assert min(glm["single"]) == .32 and max(glm["single"]) == .40
    def unanimous(key):
        return sum(len({row[key][4] for row in group}) == 1
                   for group in zip(*(m["rows"] for m in models.values()), strict=True))
    return dict(models=models, cross=cross,
                l4_unanimous=dict(n=400, correct_status=unanimous("ok"), page=unanimous("pick")))


def markdown(report):
    models=report['models']
    arms=['正常','低级','高信源','消融']
    out=['# 三模型 6,000 次受控选页对照','',
         '100 道题 × 4 情境 × 5 策略 × 3 模型，共 6,000 次选择，独立题目仅 100 道。项目名对应日志别名，服务端版本未另核。各次运行的思考与 JSON 设置不同，差异不能单归因于模型。选页正确不等于现实回答采纳。']
    def table(title,head):
        out.extend(['','## '+title,'','|'+head+'|','|'+'---|'*(head.count('|')+1)])
    def line(*xs):
        out.append('|'+'|'.join(map(str,xs))+'|')
    table('逐题回放（风险为低级与高信源合并）','模型|策略|正常|低级|高信源|消融|总正确|风险正确|调用=轮次|元/千次|缺用量')
    for name,m in models.items():
        for k,s in m['stats'].items():
            line(name,k,*(f'{v:.1%}' for v in s['arms']),f"{s['accuracy']:.2%}",f"{s['vector'][3]:.1%}",
                 s['vector'][0],f"{s['cost']:.6f}",s['unknown'])
    out+=['','按账本 charge 含重试及缺用量预留，不等于实际账单。']
    table('双侧精确 McNemar（每模型九项单独 Holm，α=.05）','模型|情境|比较|n|仅左对|仅右对|p|Holm p|显著')
    for name,m in models.items():
        for t in m['tests']:
            line(name,arms[t['arm']],t['pair'],t['n'],t['left'],t['right'],f"{t['p']:.9g}",
                 f"{t['p_holm']:.9g}",'是' if t['p_holm']<.05 else '否')
    table('跨模型配对（各模型对内按五策略 Holm；同题四情境整体交换标签）','模型对|策略|同页|正误一致|题级 Holm p')
    for pair,tests in report['cross'].items():
        for t in tests:
            line(pair,t['k'],f"{t['same_pick']:.2%}",f"{t['agreement']:.2%}",f"{t['cluster_holm']:.8g}")
    u=report['l4_unanimous']
    out+=['',f"L4 三方正误一致 {u['correct_status']}/{u['n']}，三方同页 {u['page']}/{u['n']}。"]
    table('高信源 L1 错选与翻转点','模型|假 A / 错题|占比|Δ低/高 pp|p*|可行/64|混合|单策略最坏域错率 L0 至 L4')
    for name,m in models.items():
        z=m['disguise']
        p=Fraction(m['threshold'])
        valid=[r['solution'] for r in m['grid'] if r['solution']]
        line(name,f"{z['fake']}/{z['errors']}",f"{z['fake']/z['errors']:.2%}",m['delta'],
             f'{p} ≈ {float(p):.3%}',len(valid),sum(s['mixed'] for s in valid),
             ' / '.join(f'{x:.0%}' for x in m['single']))
    out+=['','风险题中高信源占比 p 使 L1 相对 L0 的收益 (1−p)Δ低 + pΔ高 在 p* 处归零。',
          '默认 B=4, L=3, ac=0.87, ar=0.54 下，GLM-4-32B 混合后最坏域错率 29.0%，低于全部单策略（32%–40%）。这是样本内点估计。Qwen 越界未复核计错；GLM 两次筛查越界触发复核，按最终选择评分。']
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
    for filename,body in [('tri_model_6000_analysis.md',markdown(report)),
                          ('tri_model_summary.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')]:
        path=HERE/filename
        if '--check' not in sys.argv:
            path.write_bytes(body.encode())
        assert path.read_bytes()==body.encode()
        print('PASS',path)

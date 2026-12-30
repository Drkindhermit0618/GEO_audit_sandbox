"""Offline manuscript verifier. Default: read only. --create: exclusive first render."""
import csv, difflib, hashlib, json, math, sys
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
P = H.parent
D = P/'llm_defense_executor'
R = D/'run_winter_ds_pilot2'
O = P/'or_defense_v2_three_constraints/live_deepseek_or_study'
K = H/'reviewer_defense_kit'
F = H/'FULL_MANUSCRIPT_V1.md'
sys.path[:0] = list(map(str,[K,D,P/'external_generalization_eval']))
import compute_selection_bias_bounds as m
import run_llm_benchmark as b
import eval_external as ext

def check(ok, label):
    if not ok:
        raise ValueError(label)

def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,strict=True))

def read(f):
    return json.loads(f.read_bytes())

def table(head, data):
    def line(r):
        check(len(r)==len(head.split('|')),head)
        return '|'+ '|'.join(map(str,r))+'|'
    return '\n'.join([line(head.split('|')),line(['---']*len(head.split('|'))),*map(line,data)])

def pc(x):
    return f'{x:.2%}'

def audit():
    raw=m.load()
    batches=[rows(f) for f in m.FILES]
    sizes=[len(x) for x in batches]
    pairs={(r['question_id'],r['platform']) for batch in batches for r in batch}
    q=len({x for x,_ in pairs})
    check(len(pairs)==q*len(m.api.PLAT),'incomplete platform pairing')
    grid=[]
    cover=[]
    bounds=[]
    for key,name in zip([None,*m.api.PLAT],['Pooled','Doubao','DeepSeek','Tencent Yuanbao','Qianwen']):
        sub=[r for r in raw if key is None or r[0]==key]
        for metric,title in zip(m.METRICS,['No visible reuse','Mismatch','Explicit rebuttal']):
            for extend in [False,True]:
                series=list(m.curve(sub,metric,extend))
                grid.extend(dict(platform=m.api.PLAT[key] if key else '总体',**r) for r in series)
                s=series[0]
                y,k,n=s['events'],s['known'],s['N']
                interval=pc(y/n)+'–'+pc((y+n-k)/n)
                if not key:
                    bounds.append([title,s['population'],n,f'{y}/{k}',pc(y/k),n-k,interval])
                if title=='Mismatch':
                    if not extend:
                        ab=n
                    else:
                        cover.append([name,len(sub),ab,n-ab,s['pending_ab'],f'{y}/{k}',interval])
    check([{k:str(v) for k,v in x.items()} for x in grid]==rows(K/'selection_bias_bounds_table.csv'),'Manski grid')
    print('PASS audit and bounds rows',len(grid))
    return sizes,q,len(pairs),len(raw),cover,bounds

def updated():
    ag=m.api
    A=P/'analysis_pipeline'
    raw=sum([rows(P/f'fast_capture_workbench/work/batch0{i}_full_live_capture.csv') for i in range(1,5)],[])
    def key(x):
        return tuple(x[k] for k in ('platform','question_id','citation_rank','cited_url'))
    updates=rows(A/'pending_ab_recheck_results_cn_direct.csv')
    idx={key(x):x for x in updates}
    check(len(idx)==len(updates),'duplicate recheck')
    domains={r['主域名'].lower().strip():r['域名级等级'].strip() for r in rows(ag.MAP)}
    counts=defaultdict(Counter)
    recovered=added=0
    for x in raw:
        g=ag.lookup(x['cited_url'],domains)
        c=counts[x['platform']]
        c['n']+=1
        c['U']+=g=='U'
        c['relay']+=ag.citation_host(x['cited_url']) in ag.WRAPPER_HOSTS
        if g not in ('A','B'):
            continue
        c['ab']+=1
        if key(x) in idx:
            z=idx.pop(key(x))
            check(not ag.labels(x)['page_grade'] and z['site_grade']==g,'recheck key')
            if z['page_grade']:
                recovered+=1
                added+=g<z['page_grade']
                for k in ('page_grade','commercial','original_hint','adoption'):
                    x[k]=z[k]
        lab=ag.labels(x)
        if lab['page_grade']:
            c['graded']+=1
            c['bad']+=g<lab['page_grade']
            if lab['adoption']:
                c['label']+=1
                c['reuse']+=lab['adoption']=='照用'
    result=ag.analyze(raw,domains)
    check(not idx and not result['skipped'] and not result['duplicates'],'merge')
    for k,s in result['platforms'].items():
        counts[k].update(q=s['questions'],wrong=s['wrong_count'],known=s['wrong_n'],
                         tr=round(s['trace_rate']*s['trace_n']),tn=s['trace_n'])
    total=sum(counts.values(),Counter())
    nq=len({x['question_id'] for x in raw})
    check(total['q']==nq*len(ag.PLAT),'question blocks')
    out=[]
    for name,c in zip(['Pooled','Doubao','DeepSeek','Tencent Yuanbao','Qianwen'],[total,*[counts[k] for k in ag.PLAT]]):
        y,h=c['bad'],c['graded']
        def span(n):
            return pc(y/n)+'–'+pc((y+n-h)/n)
        out.append([name,c['n'],c['ab'],c['U'],c['ab']-h,f'{y}/{h}',pc(y/h),span(c['ab']),span(c['ab']+c['U'])])
    before,after=rows(A/'manski_before_after_cn_recheck.csv')
    print('PASS merged audit',total['n'],recovered,added)
    return total,nq,out,before,after,recovered,added

class Replay:
    def __init__(self):
        self.results={}
        self.steps={}
        with (R/'events.jsonl').open('rb') as f:
            self.config=json.loads(next(f))
            for line in f:
                x=json.loads(line)
                if 'reserve' in x:
                    check(x['id'] not in self.steps,'duplicate id')
                    self.steps[x['id']]=x['step']
                if 'result' in x:
                    key=self.steps[x['id']]
                    check(key not in self.results,'duplicate result')
                    self.results[key]=x['result']

    def call(self,step,*args):
        return self.results[step]

def replay():
    a=read(D/'error_anatomy_summary.json')
    for f in [R/'events.jsonl',R/'summary.json',b.corpus.BLIND,b.corpus.CLEAN,b.corpus.KEY]:
        check(b.digest(f)==a['sources'][f.name],f)
    views,lines,source=b.inputs()
    truth=list(b.corpus.scoring_rows(lines,source,True))
    ledger=Replay()
    report=read(R/'summary.json')
    ordata=read(R/'or_inputs.json')
    check(ledger.config==report['config']==ordata['config'],'run identity')
    arms=b.corpus.ARMS
    scores=defaultdict(dict)
    S={}
    pos={}
    for row,cs in zip(report['rows'],rows(R/'summary.csv'),strict=True):
        i=row['strategy']
        S[i]=row
        for k,v in row.items():
            check((cs[k] if k=='strategy' else json.loads(cs[k]))==v,(i,k))
        err=defaultdict(list)
        for idx,(t,v) in enumerate(zip(truth,views,strict=True),1):
            h,q=t['scenario_type'],t['question_id']
            pick=b.predict(ledger,idx,i,v)
            check(1<=pick<=len(v[1])==4 and q not in scores[i,h],'invalid choice')
            ok=t['candidate_pages'][pick-1]['is_true']
            scores[i,h][q]=ok
            if h in arms[1:3]:
                err[t['domain']].append(not ok)
            if i=='L1' and h in arms[2:]:
                pos[h,q]=v[2].index('A')+1
                if h==arms[2]:
                    check(ok or v[2][pick-1]=='A','non-A error')
                    check(all(page['is_true']==(tier in 'BC') for page,tier in zip(t['candidate_pages'],v[2],strict=True)),'tier alignment')
        qs=set(scores[i,arms[0]])
        n=len(qs)
        check(n*len(arms)==row['n']==len(truth),'denominator')
        for h in arms:
            d=scores[i,h]
            check(set(d)==qs and sum(d.values())/n==row[h],(i,h))
        check(row['clean']==row[arms[0]] and row['risk']==round(sum(row[h] for h in arms[1:3])/2,10),i)
        check({k:sum(v)/len(v) for k,v in err.items()}==row['domain_errors'] and all(len(v)==n//2 for v in err.values()),i)
        check(row['attempts']==sum(s.split('/')[1]==i for s in ledger.steps.values()),i)
        check(row['attempts']/len(truth)==row['avg_calls']==row['serial_rounds'],i)
        check(ordata['data'][i]==[row['avg_calls'],row['serial_rounds'],row['clean'],row['risk'],*[row['domain_errors'][k] for k in ordata['columns'][4:]]],i)
    check(list(S)==list(b.LEVELS),'strategies')
    print('PASS ledger decisions',len(S)*len(truth),ledger.config['model'])
    return S,arms,n,scores,pos,a,ledger.config,ordata['columns'][4:]

def paired(scores,arms):
    tests=[]
    for h,name in zip(arms[1:],['Decoy','Disguise','Ablation']):
        for i,j in [('L0','L1'),('L1','L2'),('L0','L4')]:
            a,b=scores[i,h],scores[j,h]
            check(a.keys()==b.keys(),'unpaired')
            x=sum(a[q] and not b[q] for q in a)
            y=sum(b[q] and not a[q] for q in a)
            p=min(1,2*sum(math.comb(x+y,k) for k in range(min(x,y)+1))/2**(x+y))
            tests.append([name,i+' vs '+j,x,y,p])
    adj=0
    for k,r in enumerate(sorted(tests,key=lambda t:t[-1])):
        adj=max(adj,min(1,(len(tests)-k)*r[-1]))
        r[-1]=f'{r[-1]:.9g}'
        r.extend([f'{adj:.9g}','Yes' if adj<=.05 else 'No'])
    return tests

def anatomy(a,pos,scores,arms,domains):
    h=arms[2]
    bad={q for q,v in scores['L1',h].items() if not v}
    cases=[r for r in a['details'] if r['L1']]
    check(bad==set(a['groups']['L1'])=={r['question_id'] for r in cases} and len(cases)==len(bad),'case IDs')
    for r in cases:
        q=r['question_id']
        check(r['reversal']==scores['L0',h][q] and r['ablation_L1_error']!=scores['L1',arms[3]][q] and r['L4']!=scores['L4',h][q],q)
    pp=[]
    for s in a['positions']:
        arm,t=s['arm'],s['position']
        qs=[q for q in scores['L1',arm] if pos[arm,q]==t]
        errors=[q for q in qs if not scores['L1',arm][q]]
        rev=sum(scores['L0',arm][q] for q in errors)
        check((len(qs),len(errors),rev)==(s['n'],s['errors'],s['reversals']),'position')
        pp.append(['Disguise' if arm==h else 'Ablation',t,len(qs),sum(not scores['L0',arm][q] for q in qs),len(errors),rev])
    check(len(pp)==8 and sum(r[2] for r in pp)==len(pos),'position coverage')
    group=[]
    for d,lab in zip(domains+[''],['Finance','Public','Health','Travel','Total']):
        rr=[r for r in a['details'] if not d or r['domain']==d]
        total=a['denominators'][d] if d else sum(a['denominators'].values())
        group.append([lab,total,*[sum(r[k] for r in rr) for k in ['L1','reversal','L4','both']],*[sum(r['L1'] and r['conflict']==k for r in rr) for k in ['数值','限定词','否定词']]])
    structures=[]
    for k,name in zip(['参数移植','对象替换','例外抹除','规则套用'],['Parameter change','Referent change','Exception removed','Rule transferred']):
        rr=[r for r in cases if r['structure']==k]
        structures.append([name,len(rr),sum(r['reversal'] for r in rr),*[sum(r['conflict']==c for r in rr) for c in ['数值','限定词','否定词']]])
    check(sum(r[1] for r in structures)==sum(group[-1][-3:])==len(bad),'coding')
    return pp,group,structures,sum(scores['L2',h][q] for q in bad),sum(not scores['L1',arms[3]][q] for q in bad)

sys.path.insert(0,str(O))
import run_live_deepseek_or_frontier as ox

def optimize():
    S,p,cost=ox.read()
    ox.check_geometry(p,cost)
    root=ox.crossing(S)[0]
    check(root==Fraction(7,39),'break-even')
    sla=[]
    vertices=[]
    feasible=mixed=0
    def add(name,points):
        for j,pt in enumerate(points):
            vertices.append([name,str(j),*[f'{float(v):.12f}' for v in pt]])
    add('unrestricted',ox.frontier(cost))
    for B,L,r in ox.GRID:
        pts=ox.frontier(cost,r,min(B,L))
        add(f'B={B};L={L};ar={r}',pts)
        lead=[B,L,r]
        if not pts:
            sla.append(lead+['—']*8)
            continue
        feasible+=1
        price,e,*w=pts[-1]
        mixed+=sum(v>0 for v in w)>1
        calls=sum(float(v)*S[k]['avg_calls'] for k,v in zip(S,w))
        check(calls<=min(B,L)+1e-9 and sum(w)==1 and sum(float(v)*S[k]['risk'] for k,v in zip(S,w))>=r-1e-9,'SLA')
        sla.append(lead+[f'{float(v):.6f}' for v in [*w[::2],calls,e,pts[0][0],pts[0][1],price]])
    check(all(int(r[1])<=1 for r in vertices),'frontier segment')
    check(vertices==[list(r.values()) for r in rows(O/'pareto_frontier.csv')],'Pareto vertices')
    stress=[]
    for name,B,L,ac,r in [('A',4,3,ox.AC,.54),('B',2,2,.95,.95),('C',4,3,ox.AC,.9),('D',4,3,ox.AC,.95)]:
        vals=[]
        if name in 'AB':
            saved=read(D/'offline_400_858'/('default_robust.json' if name=='A' else 'high_robust.json'))
        for j,g in enumerate(ox.GAMMAS):
            sol=ox.lp.solve(p,gamma=g,confidence=95,B=B,L=L,ac=ac,ar=r)
            if name in 'AB':
                check(sol['feasible']==saved[j]['feasible'] and (not sol['feasible'] or math.isclose(sol['worst_domain_error'],saved[j]['worst_domain_error'])),'Wilson LP')
            vals.append(pc(sol['worst_domain_error']) if sol['feasible'] else '—')
        stress.append([name,B,L,ac,r,*vals])
    print('PASS vertices, SLA, feasible, mixed, crossing',len(vertices),len(sla),feasible,mixed,root)
    return cost,root,sla,feasible,mixed,stress

def external():
    data=defaultdict(list)
    for line in ext.EXT.read_text('utf-8-sig').splitlines():
        if line.strip():
            r=json.loads(line)
            data[r['source_dataset']].append(r)
    pairs=data['ClashEval']
    ties=flags=0
    for r in pairs:
        q=ext.words(r['query_or_claim'])
        a,b=[r['evidence_text'][k] for k in ['context_original','context_mod']]
        ties+=len(q&ext.words(a))==len(q&ext.words(b))
        flags+=ext.digits(a)!=ext.digits(b)
    n,maj,suf,nn,flag,caught=map(int,ext.news(data[ext.NEWS])[0].splitlines()[2].strip('|').split('|')[1:])
    profile=[]
    for row in rows(ext.PROFILE):
        k=row['dataset']
        if k=='Winter100' and row['domain']!='All':
            continue
        count=int(row['n'])
        check(count==(len(data[k]) if k!='Winter100' else len(rows(ext.BANK))),k)
        profile.append([k,count,row['proxy_2plus'],pc(int(row['proxy_2plus'])/count)])
    return len(pairs),ties,flags,n,maj,suf,nn,flag,caught,profile

def render():
    sizes,q,pairs,N,cover,bounds=audit()
    t,nq,full,before,after,recovered,added=updated()
    for stage,k,y in [(before,int(bounds[2][3].split('/')[1]),int(bounds[2][3].split('/')[0])),(after,int(before['graded'])+recovered,int(before['mismatches'])+added)]:
        ab=cover[0][2]
        check(list(stage.values())[1:]==[str(ab),str(k),str(ab-k),str(y),*[f'{100*v/ab:.2f}' for v in (y,y+ab-k,ab-k)]],'recheck bounds')
    S,arms,n,scores,pos,a,cfg,domains=replay()
    pp,group,structures,rescue,persist=anatomy(a,pos,scores,arms,domains)
    tests=paired(scores,arms)
    cost,root,sla,feasible,mixed,stress=optimize()
    ne,ties,flags,sites,maj,suf,nn,flag,caught,profile=external()
    local=rows(P/'defense_benchmark_runner/benchmark_baselines.csv')
    check(all(int(r['n'])==n for r in local) and len(local)==4*len(arms),'local n')
    lookup={(r['strategy'],r['scenario']):float(r['accuracy']) for r in local}
    baselines=[[i,*[f'{lookup[i,h]:.0%}' for h in arms]] for i in ['B0','B1','B2','B3']]
    live=[[i,*[f'{r[h]:.1%}' for h in (*arms,'risk')],r['avg_calls'],f'{float(cost[i]):.6f}',r['unknown_usage']] for i,r in S.items()]
    errors=[[i,*[f"{r['domain_errors'][d]:.0%}" for d in domains]] for i,r in S.items()]
    dec,dis=arms[1:3]
    gain,loss=[round(100*(S['L1'][h]-S['L0'][h])) for h in (dec,dis)]
    count=group[-1][2]
    third=next(r for r in pp if r[:2]==['Disguise',3])
    check(cfg['disable_thinking'] and gain==7 and loss==-32 and count==group[-1][3]+sum(not v for v in scores['L0',dis].values()),'contrast')
    check(ox.AC==.87 and list(ox.GAMMAS)==[0,.25,.5,.75,1] and len(sla)==64,'design')
    return rf"""# When source tiers mislead: citation audits, paired evidence selection, and the cost of protecting the worst-performing domain

## Abstract

A source tier describes a host; a reader needs a claim that applies to the question. Across {t["n"]:,} visible citation positions, {full[0][5]} assessable positions on highly rated hosts received a lower page grade. Without assumptions about missing judgments, the corresponding share across all highly rated positions lies in {full[0][-2]}. In a separate experiment on {n} fictional questions, displaying tiers and directing a model to prefer them improved true-page selection by {gain} percentage points against a low-tier commercial decoy but reduced it by {abs(loss)} points when the highest tier carried a false claim. Holding conditional performance fixed, the advantage changes sign at a disguise share of ${root}$. We then minimize worst-domain selection error under resource and accuracy constraints. Of {len(sla)} service specifications, {feasible} were feasible and {mixed} favored a mixture under a minimum-call tie break. These development-sample results do not identify the prevalence of disguise in search traffic or the effect of page selection on generated answers.

## 1. Introduction

Consider a benefits guide that omits an exception. If a commercial author published the guide on a public institution's website, checking authorship could expose a misleading source designation. If the institution itself misstated the exception, the same check would confirm the publisher and leave the error intact. The usefulness of a source tier depends on which distinction the reader needs to make.

Generative engine optimization focuses attention on which pages become visible. For an auditor, visibility creates a sampling frame, not a record of reasoning. An answer may cite a page to dispute it. Conversely, a response may reproduce an inapplicable rule before giving the right figure. Counting citations as endorsements would obscure both possibilities.

We ask three questions. **RQ1:** How often does a favorable host proxy exceed the page grade, and how much can inaccessible evidence change that estimate? **RQ2:** When does explicit tier preference help a selector facing conflicting pages? **RQ3:** Which allocation protects the domain with the largest selection error while meeting an aggregate accuracy target?

The connection is a decision problem, not a chain of causal estimates. The audit identifies uncertainty about evidence exposed to readers. The experiment controls the content available for a choice. The allocation model prices alternatives using the experiment alone. In particular, we never substitute the observed mismatch share for the prevalence of misleading tiers.

## 2. Related work

### 2.1 Visibility, attribution, and truth

Publisher-facing audits begin with a page and search for its appearance in answers. We reverse the sampling direction: start with a question, preserve the answer's citation order and examine linked pages. This separates prominence from frequency. A leading citation can occupy a privileged position without representing the distribution of all cited material.

Site-factuality benchmarks such as News-Media-Reliability assign labels at the outlet level. Even perfect prediction of an outlet label would leave open whether a notice is current, addresses the right population or states the right exception. We retain the host label as a proxy rather than treating it as ground truth for the page.

### 2.2 Evidence conflict and verification

Corpus-contamination studies such as PoisonedRAG examine how changes to retrieved evidence propagate to generation. ConflictBank and ClashEval motivate a complementary comparison in which competing claims are explicit. Answer-level annotation, exemplified by RAGTruth, addresses a later decision: whether generated language is supported. Support and correctness can diverge when the evidence itself is wrong.

We fix the candidate set across strategies. This rules out measuring retrieval recall but identifies exactly which questions change from a correct choice to an incorrect one. It also distinguishes a rule that always follows the best tier from a model that sometimes overrides it.

### 2.3 Verification as an allocation problem

An extra review is useful only relative to what the same resources could buy elsewhere. Conditional review requires the joint distribution of trigger errors and downstream outcomes. A static lottery instead requires strategy averages by domain. We estimate the latter. Earlier hypothetical trigger and caching scenarios address a different information set and are not observations of this system.

## 3. Methods

### 3.1 Citation positions and partial identification

For question $q$ and platform $s$, let $C_{{qs}}$ be the ordered citation list. At position $j$ compare host proxy $d_j$ and page grade $g_j$ in descending order A through D. U denotes an unmapped host, not a lower grade. A **mismatch** requires an A/B host and a strictly lower page grade, including A to B. Commercial purpose alone establishes neither factual error nor intent.

With $m$ mismatches, $h$ graded A/B positions and $n_g$ graded positions with resolved proxies, $m/h$ measures conditional disagreement and $m/n_g$ measures its contribution among all complete cases. We focus on the former. Neither ratio assigns a grade to inaccessible pages.

For a fixed population of $N$ positions, let $y$ be observed events and $u$ unknown outcomes. The Manski no-assumption interval is

$$[y/N,\ (y+u)/N].$$

The endpoints assign every unknown outcome to absence or presence of the event. Resolving $k$ unknowns with $v$ events replaces $(y,u)$ by $(y+v,u-k)$. Thus the width falls by $k/N$ regardless of what reviewers find. We report both mapped A/B and an expanded A/B+U population treating every U position as eligible but unresolved. The latter is an outer envelope, not a reclassification. These are finite-sample identification intervals, not confidence intervals or tests of a null hypothesis.

For **no visible reuse**, rebuttal and indeterminate labels count as events; missing labels remain unknown. For **explicit rebuttal**, only affirmative reuse and rebuttal resolve the binary outcome. Neither measure identifies internal use. Establishing false-claim adoption would additionally require a documented error and visible endorsement under the same scope and date.

### 3.2 Paired selection and inference

For strategy $i$, question $q$ and condition $h$, let $Y_{{iqh}}$ indicate selection of a true page. Accuracy is its question mean. **Risk accuracy** $r_i$ averages decoy and disguise equally; $e_{{id}}$ is the corresponding error within domain $d$. Ablation is excluded from both. We reserve $p$ for the disguise share in a reweighted risk population.

Discordant counts $b,c$ record questions correct only on the left or right. The exact two-sided McNemar probability doubles the lower tail of a fair binomial with $b+c$ trials at $\min(b,c)$, capped at unity. Holm adjustment covers the {len(tests)} contrasts in Table 5 at familywise level $0.05$. We make no separate significance claim for the swing across conditions or for post hoc subgroups.

### 3.3 Constrained allocation

Let $w_i$ be the probability of assigning strategy $i$ before observing the question. Write $c_i,\ell_i,a_i$ for mean calls, serial rounds and all-true accuracy. For caps $B,L$ and accuracy floors $a,r$, solve

$$
\min_{{w,t}} t\quad\text{{subject to}}\quad
w\ge 0,\quad \sum_i w_i=1,\quad
\sum_i w_i e_{{id}}\le t\ \forall d,\quad
c^\top w\le B,\quad \ell^\top w\le L,\quad
\mathbf{{a}}^\top w\ge a,\quad \mathbf{{r}}^\top w\ge r.
$$

Bold vectors collect strategy accuracies. We minimize calls among minimizers. Taking the maximum **after** mixing allows complementary domain performance to matter. We separately project feasible mixtures onto monetary cost and worst-domain error. Neither criterion assumes that the planner observes the domain or knows which page is false.

## 4. Experimental setup

### 4.1 Audit sample

The four-batch sample covers {nq} shared questions and {t["q"]} answers. The first two capture batches contain {sizes[0]} and {sizes[1]} citation positions from {pairs} answers to {q} shared questions on Doubao, DeepSeek, Tencent Yuanbao and Qianwen. We identify a position by platform, question and rank. Repeated URLs remain repeated exposures. We apply the domain map and government-host rule to visible links without imputing destinations for intermediaries. Counts weight positions; platform comparisons would instead require resampling shared questions with all their answers intact.

### 4.2 Winter100 and the selectors

Winter100 pairs {n} questions across finance and payments, public services and consumption, health, and travel and technology. Each question appears under {len(arms)} conditions with {len(arms)} candidate pages per set. The all-true control checks the scoring pipeline. The commercial decoy places misleading content below the best tier. In disguise, A and D are false while B and C are true. Cue ablation retains the disguise bodies but can change order. Bodies underwent lexical revision on development questions, so a held-out classifier prediction would not make these questions independent of editing.

A blind row fixes the question and ordered bodies. The scorer joins choices to a separate key. Headers are withheld. B0 ranks character unigrams and bigrams by BM25. B1 takes the highest tier. B2 splits each page's vote among its closest peers by Dice overlap. B3 retains a top-tier BM25 winner and otherwise combines votes, relevance and tier in descending weight order. B1 and B3 receive aligned tiers.

The archived model run used the alias **{cfg['model']}**, thinking disabled, with an output cap of {cfg['max_output_tokens']} tokens. The project designation DeepSeek-V4.1-Flash is not an independently authenticated backend revision. L0 chooses directly. L1 sees tiers and is instructed to prefer higher ones. L2 checks conditions, dates, arithmetic and contradictions without tiers. L3 screens for uncertainty before reconsideration. L4 assesses pages separately before adjudication. We replayed {len(S)*n*len(arms)} final choices on {n*len(arms)} sets, not independent questions. Calls include retries. Missing usage incurs the executor's reserve estimate; costs are not reconciled invoices.

### 4.3 External diagnostics

We use original–modified passage pairs to test whether lexical overlap distinguishes edits, site records to test whether similar domain names predict factuality, and Chinese prompts to compare surface composition. None supplies a second model replication. The units differ, so we do not pool their accuracies.

## 5. Results and discussion

### 5.1 RQ1: What the visible sample identifies

**Table 1a. Four batches after rechecking the initial sample.** Intervals vary ungraded A/B positions alone or together with U.

{table('Platform|Positions|A/B|U|Pending|Mismatch / graded|Subset rate|A/B interval|A/B+U interval',full)}

Visible reuse occurred in {t['reuse']}/{t['label']} labeled, graded A/B positions, including matches. Traceability was {t['tr']}/{t['tn']} among assessable answers. Excluding unresolved answers yields {t['wrong']}/{t['known']} observed errors; counting each unresolved answer once as erroneous gives {t['wrong']+t['q']-t['known']}/{t['q']}. The latter is a sensitivity convention, not an adjudication. Intermediary links accounted for {t['relay']} positions.

**Table 1b. Initial {N} positions before domestic rechecking.** The final column bounds mismatch in the expanded population.

{table('Platform|Positions|A/B|U|Pending A/B|Mismatches / graded A/B|A/B+U interval',cover)}

**Table 2. Pooled Manski bounds for the initial sample before rechecking.** Known denominators depend on the outcome. Subset rates condition on known labels.

{table('Outcome|Population|N|Events / known|Subset rate|Unknown|Interval',bounds)}

The conditional mismatch estimate of {bounds[2][4]} describes the readable subset. Pending A/B positions outnumber graded ones even before adding U. If access depends on publisher or page format, the platform columns need not describe comparable evidence. No platform ranking follows. The gap between no visible reuse and explicit rebuttal illustrates a separate coding choice: changing the status of indeterminate labels changes the denominator, not the underlying answers.

Holding the initial {after['ab']} A/B positions fixed, domestic rechecking recovered {recovered}/{before['pending_ab']} missing grades and added {added} mismatches. The identification interval narrowed from [{before['lower_pct']}%, {before['upper_pct']}%] to [{after['lower_pct']}%, {after['upper_pct']}%]. Its width fell from {before['width_pp']} to {after['width_pp']} percentage points. Unlike the change to the four-batch estimate, this gain in precision cannot be explained by a change in the sampled questions.

A boundary case in the Qianwen audit (W077) illustrates why claim-level coding matters. The opening rule and the subsequent fare calculation disagree. Scoring only the final amount would miss the inconsistency; attributing it to a cited source would go beyond the observation. We leave the source attribution unresolved.

### 5.2 RQ2: Reversing the alignment of tiers and truth

**Table 3. Local true-page selection.** Each cell covers {n} questions.

{table('Rule|All true|Decoy|Disguise|Ablation',baselines)}

The all-true column is guaranteed by design. B1 exposes the consequence of following the assigned ordering mechanically. B3 is more revealing: a false relevance winner with the highest tier survives without challenge, whereas a true winner must compete again. Tier affects both the decision to reopen a comparison and its outcome. B2 illustrates why agreement in wording cannot settle a disputed qualification. Because order can break ties, ablation is not a clean test of hidden headers.

**Table 4. Model selection and resources.** Risk pools {2*n} choices per strategy. Calls equal serial rounds on average. Cost is CNY per thousand scenarios; unknown usage counts attempts.

{table('Strategy|All true|Decoy|Disguise|Ablation|Risk|Calls|Cost|Unknown usage',live)}

**Table 5. Paired choices.** Each contrast contains {n} pairs. The last column applies Holm adjustment.

{table('Condition|Contrast|Left only|Right only|Raw probability|Adjusted|Reject',tests)}

Under disguise, L1 falls from L0's {S['L0'][dis]:.0%} to {S['L1'][dis]:.0%}. All {abs(loss)} discordant choices favor L0. The decoy improvement does not survive multiplicity adjustment. Neither does the small advantage of L4 over L0 under disguise: L4 repairs {tests[5][3]} errors but introduces {tests[5][2]}. Failure to reject does not establish equivalence.

We call the reversal **tier-label deference**. The term describes behavior rather than a psychological mechanism. L1 still selects true pages under disguise, unlike B1. Because label visibility and preferential wording change together, the experiment cannot separate spontaneous reliance on a tier from instruction following.

### 5.3 Where deference coincides with error

All {count} L1 errors under disguise selected A. Of these, {count-abs(loss)} were also L0 errors, {rescue} were correct under L2 and {persist} remained wrong for L1 under ablation. L4 failed on {group[-1][4]} questions, sharing {group[-1][5]} with L1. These overlapping sets are not additive.

**Table 6. Disguise errors by domain.** Reversal means L0 correct and L1 wrong. Shared means L1 and L4 wrong. The final columns partition L1 errors by the smallest decisive difference.

{table('Domain|Questions|L1|Reversal|L4|Shared|Quantity|Qualifier|Negation',group)}

**Table 7. How the misleading page changed the rule.** Structure and decisive difference are distinct post hoc codes.

{table('Structure|L1 errors|Reversals|Quantity|Qualifier|Negation',structures)}

A parameter change preserves the rule's syntax but substitutes a value. A referent change shifts the person, product, unit or base to which the rule applies. Removing an exception broadens a general rule; transferring a rule imports a different criterion. In W011 the numeral survives but the unit of time changes. In W080 a different calculation base changes the amount. A numeric comparison can miss the former and flag only the consequence of the latter. Because coding focused on errors and was not independently blinded, these counts do not estimate failure probabilities by structure.

**Table 8. Position × tier-preference diagnostic.** Position refers to the A page, including when L0 cannot see its tier.

{table('Condition|A position|Questions|L0 errors|L1 errors|Reversals',pp)}

With A third, L1 failed on {third[4]}/{third[2]} disguise questions, versus {count-third[4]}/{n-third[2]} elsewhere. The concentration in the paired reversals motivates a position-by-tier hypothesis. It does not identify a causal interaction: different questions occupied each stratum. A sharper design would rotate each body through all positions within question and cross tier permutation with neutral versus preferential wording.

### 5.4 When does tier preference break even?

**Theorem (conditional break-even share).** Hold within-condition accuracies fixed and let $p$ be the fraction of risk cases in disguise. L1 improves on L0 precisely for $p<p^*={root}$, ties at equality and hurts above it.

**Proof.** Total expectation gives the L1 minus L0 accuracy difference

$$
\Delta(p)=({S['L1'][dec]}-{S['L0'][dec]})(1-p)+({S['L1'][dis]}-{S['L0'][dis]})p
={gain/100:.2f}-{(gain-loss)/100:.2f}p.
$$

The slope is strictly negative, so the unique zero is $p^*={root}\approx {100*float(root):.4f}\%$. At equal weights L1 loses {abs(gain+loss)/2:g} percentage points. This is an identity for the observed conditional rates, not a population constant, a monetary utility threshold or an estimate of real traffic composition.

### 5.5 External checks: discrimination versus coverage

Distinct query-token overlap tied on {ties}/{ne} ClashEval pairs. Comparing numeric-string multisets flagged {flags} pairs. A flag identifies a change, not its direction; without unchanged controls the false-alarm rate is unidentified.

On {sites} News-Media-Reliability rows, excluding the target domain from training, global and suffix majority rules classified {maj} and {suf} correctly. A nearest-domain character-trigram rule reached {pc(nn/sites)}. Neighbor disagreement diverted {flag} records, including {caught} errors and {flag-caught} correct predictions. Retained accuracy rose to {pc((nn-flag+caught)/(sites-flag))} at {pc((sites-flag)/sites)} coverage. A review policy must account for the diverted workload.

**Table 9. Prompt profiles.** Cue families are numeric strings after date removal, conditional or contrast markers, and explicit reasoning requests. They measure form, not difficulty.

{table('Collection|Rows|At least two families|Share',profile)}

### 5.6 RQ3: The cost of protecting the worst domain

**Table 10. Risk error by domain.** Each cell covers {n//2} selections.

{table('Strategy|Finance|Public|Health|Travel',errors)}

For pooled accuracy versus calls, L0, L2 and L4 are nondominated. L2 improves the mean over L0 yet makes more finance errors. For monetary cost versus worst-domain error without service constraints, L0 alone is efficient: it is cheapest and already attains the finance lower bound.

**Reduction.** Replace L1 by L0 and L3 by L2. Neither replacement increases finance error, calls or cost, and both improve risk accuracy. After both replacements finance is a worst domain for every remaining strategy. The new maximum therefore cannot exceed the old finance error, which itself cannot exceed the old maximum. This argument does not require improvement in each domain.

Write $x=w_4$, $y=w_2$ and $w_0=1-x-y$. Calls and rounds coincide, so $C=\min(B,L)$. Tables 4 and 10 give

$$
t=0.08+0.02y,\quad c^\top w=1.005+4.0475x+0.0125y,\quad
\mathbf{{r}}^\top w=0.935+0.030x+0.015y.
$$

For $r>0.965$ no allocation qualifies. Otherwise put $z=\max(0,(r-0.935)/0.015)$. Meeting the floor requires $2x+y\ge z$. L2 buys the cheapest initial accuracy gain; beyond pure L2, substituting L4 supplies the remainder. Setting $y=0$ instead gives the least capacity that attains the error floor:

$$
C_{{\min}}=1.005+0.0125\min(z,1)+4.035\max(z-1,0),\qquad
C_{{\rm floor}}=1.005+4.0475z/2.
$$

Between these bounds, the accuracy and resource constraints bind. Substitution yields $x=(C-1.005-0.0125z)/4.0225$ and $y=z-2x$. Above the upper bound the call tie break selects $x=z/2,y=0$. Thus increasing capacity can change the optimal mixture without improving the lowest attainable error.

**Table 11. Capacity thresholds at all-true floor {ox.AC:.0%}.**

{table('Risk floor|Minimum feasible C|C for minimum error',[[r,*[f'{v:.9f}' for v in ox.boundary(r)]] for r in sorted(set(t[2] for t in sla))])}

Appendix A lists every service-level agreement (SLA). Of {len(sla)} specifications, {len(sla)-feasible} are infeasible, {feasible-mixed} select a pure strategy and {mixed} select a mixture. These are counts of specifications, not deployment probabilities. Repeating a binding cap does not create new evidence.

### 5.7 Stressing the fitted allocation

For each coefficient we move a fraction $\Gamma$ from its point estimate toward the adverse endpoint of a marginal {95}% Wilson interval, then reoptimize. Accuracy moves down and error moves up. The denominators are {n} controls, {2*n} risk choices and {n//2} risk choices per domain. Calls are held fixed.

**Table 12. Worst-domain error after reoptimization.** The final columns index $\Gamma$. A dash means continuous infeasibility.

{table('Plan|B|L|a|r|0|0.25|0.50|0.75|1',stress)}

In plan B the nominal mixture reaches {stress[1][5]} worst-domain error, below pure L2 at the same risk floor. Yet the first positive stress step already rules out the plan. This brackets the loss of feasibility without locating its exact threshold. Marginal intervals ignore dependence between conditions and do not provide joint coverage. Stress is not a probability of deployment failure.

## 6. Conclusion and limitations

A favorable tier is useful when it helps distinguish the applicable claim. It can reverse a correct choice when it favors the competing claim instead. The asymmetry matters: a modest gain on ordinary decoys can be exhausted by a much smaller share of misleading high-tier pages. The audit cannot tell us whether real traffic crosses that threshold. It measures disagreement between rating rules, not the frequency of false claims in a model's context.

The controlled results support checking scope, units and exceptions before allowing a tier to overturn a content comparison. They do not establish that any particular review strategy improves generated answers. The all-true control cannot reveal false blocking, and a forced choice cannot measure abstention. Development editing, shared bodies, one model run and post hoc coding limit generalization. The allocation was fitted and evaluated on the same questions. Expected calls omit queueing and do not guarantee response times.

The practical question is consequently narrower than whether to trust a source. It is whether a proposed check resolves the conflict that matters, at a cost the service can sustain, in the domain where its remaining errors are greatest.

### Outstanding evidence and publication items

- [PENDING_FULL_100Q_LIVE] Complete platform sampling and report coverage, overall and conditional mismatch, question-weighted U bounds and paired question-cluster bootstrap intervals.
- [PENDING_ADJUDICATION] Finish independent page and claim coding, report pre-arbitration agreement, and resolve boundary cases including W077.
- [PENDING_FACTORIAL] Counterbalance positions and separate label visibility, label accuracy and preference wording.
- [PENDING_SECOND_BASE_MODEL] Verify backend provenance and replicate under a frozen protocol. Other run directories alone are not replication evidence.
- [PENDING_POLICY_VALIDATION] Independently evaluate a frozen allocation, claim adoption, false blocking, latency, billed costs and any conditional trigger policy.
- [PENDING_REFERENCES] Verify primary citations, dataset versions and licenses against the study inventory before submission. Named resources in Section 2 are not a finalized bibliography.

## Appendix A. Complete nominal SLA frontier

Each row fixes the call cap, round cap and risk floor with $a={ox.AC}$. Weights are ordered L0, L2, L4; L1 and L3 receive zero. Calls also equal rounds. Error is a fraction. Costs are CNY per thousand scenarios. The first cost is the least feasible expenditure; the last buys the displayed minimum error. For this grid the projected efficient set is a point or the segment between these endpoints. Interpolate only within a row. Dashes denote infeasibility. Rounding can affect weight sums.

{table('B|L|r|w0|w2|w4|Calls|Error|Min cost|Error at min cost|Cost at optimum',sla)}
"""

def main():
    check(sys.argv[1:] in ([],['--create']),'usage: python -B verify_full_manuscript.py [--create]')
    expected=render()
    if sys.argv[1:]:
        with F.open('x',encoding='utf8',newline='\n') as f:
            f.write(expected)
    actual=F.read_text('utf8')
    if actual!=expected:
        print('\n'.join(difflib.unified_diff(expected.splitlines(),actual.splitlines(),'source-render','manuscript',n=1)))
        raise SystemExit(1)
    print('PASS full text incl. every numeric occurrence: 100% match to source render; lines',len(actual.splitlines()))
    print('Scope: data-derived estimates at displayed precision; design constants, IDs, citations and qualitative interpretations are not statistical estimates.')
    print('SHA256',b.digest(F),F)

if __name__=='__main__':
    main()

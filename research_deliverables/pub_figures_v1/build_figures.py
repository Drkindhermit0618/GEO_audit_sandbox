"""Offline replay. Run with Python 3.11+, Matplotlib 3.11.2, NumPy and Pillow."""
import csv, json, hashlib, io, os, tempfile
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist
from xml.etree import ElementTree as ET

if not __debug__:
    raise RuntimeError("Run without -O: assertions are mandatory")
D = Path(__file__).resolve().parent
R = D.parent
cache = tempfile.TemporaryDirectory(dir=D)
os.environ['MPLCONFIGDIR'] = cache.name
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from PIL import Image
import numpy as np

blue, red, ink, grey = '#24527A','#B44332','#334155','#CBD5E1'
mpl.rcParams.update({'font.size':7,'axes.labelsize':7,'axes.titlesize':7,
    'axes.edgecolor':grey,'text.color':ink,'axes.labelcolor':ink,
    'xtick.color':ink,'ytick.color':ink,'xtick.major.size':0,'ytick.major.size':0,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'legend.frameon':False,'svg.hashsalt':'geo_pub_v1','hatch.linewidth':.45,
    'lines.linewidth':1.3,'lines.markersize':4,'figure.facecolor':'white'})
sources = {}
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p, figs):
    raw = p.read_bytes()
    sources[p] = (figs,hashlib.sha256(raw).hexdigest())
    s = raw.decode('utf-8-sig')
    if p.suffix == '.csv':
        return list(csv.DictReader(io.StringIO(s)))
    if p.suffix == '.jsonl':
        return [json.loads(line) for line in s.splitlines()]
    return json.loads(s)
def eq(a,b):
    np.testing.assert_allclose(a,b,atol=1e-11,rtol=0)
A = R/'analysis_pipeline'
live = load(A/'batch01_13_platform_summary.csv','2')
total = live.pop()
assert total['platform']=='total' and len(live)==4
for k,v in zip(('n','gov','wrapper','answers'),(5164,2700,128,400)):
    assert sum(int(r[k]) for r in live)==int(total[k])==v
live.sort(key=lambda r:-float(r['gov_rate']))
shares = []
for r in live:
    n,g,w = (int(r[k]) for k in ('n','gov','wrapper'))
    assert int(r['answers'])==100 and (w>0)==(r['platform']=='qianwen')
    eq([g/n,w/n],[float(r[k+'_rate']) for k in ('gov','wrapper')])
    shares.append(np.array([g,n-g-w,w])*100/n)
bounds = load(A/'manski_before_after_cn_recheck.csv','2')
assert [r['stage'] for r in bounds]==['before','after']
for r in bounds:
    n,m,u = (int(r[k]) for k in ('ab','mismatches','pending_ab'))
    assert n==476==int(r['graded'])+u
    assert [f'{100*x/n:.2f}' for x in (m,m+u,u)]==[r[k] for k in ('lower_pct','upper_pct','width_pp')]

E = R/'llm_defense_executor'
S = E/'position_swap_experiment'
pos = load(S/'positions.jsonl','4')
ref = load(S/'position_swap_live_summary.json','4')
key = load(R/'winter100_controlled_corpus/clean_eval_v2/eval_answer_key_400.jsonl','3')
tri = load(R/'tri_model_6000_comparison/tri_model_summary.json','34')['models']
grid = load(R/'or_defense_v2_three_constraints/sensitivity_grid.csv','3')
# Linear interpolation of k=2 calls to the budget, not a fourth p crossover.
nodes = sorted((Fraction(r['epsilon']),Fraction(r['dynamic_calls']),Fraction(r['B']))
    for r in grid if (float(r['B']),float(r['L']),float(r['c']),r['dynamic_policy'])==(4,3,0,'k=2'))
(x,y,b),(xx,yy,_) = nodes[:2]
eps = (x+(b-y)*(xx-x)/(yy-y)).limit_denominator(10000)
assert eps==Fraction(151,802)
def picks(path,fig):
    rows = load(path,fig)
    steps = {r['id']:r['step'] for r in rows if 'step' in r}
    out = {}
    for r in rows:
        if 'pick' in r.get('result',{}):
            i,l,s = steps[r['id']].split('/')
            if l in ('L0','L1') and s=='final':
                out[int(i),int(l[1])] = r['result']['pick']
    return out
names = ['DeepSeek','Qwen','GLM-4']
arms = ['poison_low_tier_commercial','poison_high_tier_disguised']
acc, ranks, frontier, roots = [],[],[],[]
fake = errors = 0
for j,(run,alias,model) in enumerate(zip(['ds_pilot2','qwen_plus_v2','glm4_32b_v1'],
        ['ds','qwen','glm4'],tri.values(),strict=True)):
    folder = E/('run_winter_'+run)
    rows = load(folder/'summary.csv','34')
    assert [r['strategy'] for r in rows]==['L'+str(i) for i in range(5)]
    assert all(int(r['n'])==400 for r in rows)
    log = folder/'events.jsonl'
    sel = picks(log,'3')
    assert sha(log)==model['sha256'] and len(sel)==800
    a = np.zeros((2,2),int)
    f = e = 0
    for i,(q,t) in enumerate(zip(key,model['rows'],strict=True),1):
        assert q['question_id']==t['q'] and i==q['blind_line']
        if q['scenario_type'] not in arms:
            continue
        h = arms.index(q['scenario_type'])
        for l in range(2):
            k = sel[i,l]
            assert k==t['pick'][l]
            page = q['candidate_pages'][k-1] if 1<=k<=4 else {}
            ok = bool(page.get('is_true'))
            assert ok==t['ok'][l]
            a[h,l] += ok
            if h==l==1 and not ok:
                e += 1
                f += page.get('tier')=='A'
    assert all(sum(q['scenario_type']==arm for q in key)==100 for arm in arms)
    eq(a,[[100*float(r[arm]) for r in rows[:2]] for arm in arms])
    assert model['disguise']==dict(errors=e,fake=f)
    fake += f
    errors += e
    gain,loss = map(int,a[:,1]-a[:,0])
    assert [gain,loss]==model['delta']
    root = Fraction(gain,gain-loss)
    assert root==Fraction(model['threshold'])
    roots.append(root)
    acc.append(a)
    sel = picks(S/f'swap_{alias}_position01/events.jsonl','4')
    assert len(sel)==400
    mat = np.zeros((2,4))
    for l in range(2):
        for k in range(1,5):
            group = [(i,q) for i,q in enumerate(pos,1) if q['position']==k]
            t, = [r for r in ref[j]['table'] if r['domain']=='ALL' and r['level']==f'L{l}' and r['position']==k]
            assert len(group)==len({q['qid'] for i,q in group})==t['n']==50
            rate = sum(sel[i,l] not in q['correct'] for i,q in group)/50
            eq(rate,t['error_rate'])
            mat[l,k-1] = 100*rate
    assert all(np.diff(mat[0])<=0)
    ranks.append(mat)
    domains = [json.loads(r['domain_errors']) for r in rows]
    d = np.array([[r[k] for k in sorted(domains[0])] for r in domains])
    eq(d.max(1),[float(r['worst_domain_error']) for r in rows])
    sla = model['default_sla']
    assert [sla[k] for k in ('B','L','ac','ar')]==[4,3,.87,.54]
    results = list(d.max(1))
    for gamma,field in [(0,'worst_domain_error'),(1,'gamma1_upper')]:
        sol, = [r['solution'] for r in model['robust'] if r['gamma']==gamma and
                [r[k] for k in ('B','L','ac','ar')]==[4,3,.87,.54]]
        w = np.array(sol['w'])
        eq(w.sum(),1)
        assert w.min()>-1e-10
        z = NormalDist().inv_cdf(.975)
        upper = (d+z*z/100+z*np.sqrt(d*(1-d)/50+z*z/10000))/(1+z*z/50)
        val = max(w@(upper if gamma else d))
        eq([val,sol['z']],[sla[field]]*2)
        results.append(val)
    frontier.append(np.array(results)*100)
eq(np.argmax(np.array(ranks)[:,1],1),[2,2,0])
assert (fake,errors)==(157,158)
eq(np.max(np.array(ranks)[:,1],1),[70,88,92])
print('PASS: live, bounds, L0/L1, thresholds, ranks, default SLA and Wilson upper')


figs = ['fig2_live_audit_and_manski','fig3_label_backfire_and_threshold','fig4_opposite_rank_and_or_frontier']
manifest = ['# Publication figures | offline verification','',
    'Run `python -B research_deliverables/pub_figures_v1/build_figures.py` from the repository root. '
    'Python 3.11+, Matplotlib '+mpl.__version__+', NumPy '+np.__version__+', Pillow. '
    'All comparisons precede display rounding. No model calls. CSV/JSONL supply observations; '
    'the accepted JSON tables provide independent aggregate checks and optimizer weights.','']
def start(left,right,sub1,sub2,H=79):
    global fig
    fig = plt.figure(figsize=(183/25.4,H/25.4),dpi=300)
    for x,t,s in [(.012,'a   '+left,sub1),(.523,'b   '+right,sub2)]:
        fig.text(x,.945,t,size=8,weight='bold',va='top')
        fig.text(x,.865,s,size=6.7,va='top')
    fig.add_artist(plt.Line2D([.502,.502],[.06,.95],color=grey,lw=.55))
def axis(rect,xlim,xticks,ylim):
    ax = fig.add_axes(rect,xlim=xlim,ylim=ylim)
    ax.set_xticks(xticks)
    ax.set_yticks([])
    ax.set_axisbelow(True)
    ax.grid(axis='x',color=grey,lw=.45)
    return ax
def note(x,s):
    fig.text(x,.045,s,fontsize=6.5,va='bottom')
def save(i,caption,checks):
    name = figs[i-2]
    for ext in ('png','svg'):
        p = D/(name+'.'+ext)
        buf = io.BytesIO()
        fig.savefig(buf,format=ext,dpi=300,metadata={'Date':None} if ext=='svg' else {})
        data = buf.getvalue()
        if i == 2 and ext == 'svg':
            data = b'\n'.join(line.rstrip() for line in data.splitlines())+b'\n'
        if i == 2 or not p.exists():
            p.write_bytes(data)
        else:
            existing = p.read_bytes()
            if ext == 'svg':
                existing = existing.replace(b'\r\n', b'\n')
            assert existing == data, f'Protected figure differs: {p}'
        if ext=='svg':
            xml = ET.parse(p)
            assert not xml.findall('.//{*}image') and abs(float(xml.getroot().get('width')[:-2])*25.4/72-183)<.01
        else:
            with Image.open(p) as im:
                assert abs(im.info['dpi'][0]-300)<.01 and abs(im.width-183*300/25.4)<1
                im.verify()
    plt.close(fig)
    manifest.extend(['## '+name,'',f'**Figure {i}.** '+caption,'','**Verified values**','']+
        ['- '+x for x in checks]+['','**Sources** (relative to research_deliverables; SHA-256)','']+
        [f'- `{p.relative_to(R).as_posix()}` · `{h}`' for p,(ids,h) in sources.items() if str(i) in ids]+[''])
    if i == 2:
        manifest.extend([f"- {name}.{ext} SHA-256: {sha(D/(name+'.'+ext))}" for ext in ('png','svg')]+[''])
    print(name,'PNG + vector SVG OK')

start('Citation composition (%)','Manski bounds on A/B mismatch',
      f"Batches 01–13   /   100 questions   /   400 answers   /   {int(total['n']):,} citations",
      'Batches 01–02 only   /   same 476 A/B citations',74)
ax = axis([.147,.25,.333,.51],(0,100),range(0,101,25),(-.55,3.55))
labels = {'doubao':'Doubao','deepseek':'DeepSeek','yuanbao':'Yuanbao','qianwen':'Qianwen'}
checks = []
for r in [*live,total]:
    for den,suffix in [('trace_n',''),('answers','_all')]:
        n = int(r[den])
        for key in ('trace','strict'):
            k = int(r[key])
            eq(k/n,float(r[key+suffix+'_rate']))
            checks.append(f"{r['platform']} {key} ({den}): {k}/{n} = {k/n:.2%}")
for i,(r,parts) in enumerate(zip(live,shares)):
    y = 3-i
    ax.text(-4,y,labels[r['platform']]+'  '+r['n'],ha='right',va='center',size=6.6)
    x = 0
    for w,c in zip(parts,[blue,grey,red]):
        if w:
            bar = ax.barh(y,w,.61,left=x,color=c,hatch='///' if c==red else '',edgecolor='white',lw=0)
            eq(bar[0].get_width(),w)
        x += w
    eq(x,100)
    ax.text(parts[0]/2,y,f'{parts[0]:.2f}%',ha='center',va='center',color='white',weight='bold',size=6.5)
    if parts[2]:
        ax.text(86,y,f"{r['wrapper']}  ({parts[2]:.2f}%)",ha='right',va='center',size=6.5)
    checks.append(f"{r['platform']}: n={r['n']}; gov={r['gov']}, other={int(r['n'])-int(r['gov'])-int(r['wrapper'])}, wrapper={r['wrapper']}; shares "+' / '.join(f'{v:.2f}%' for v in parts))
ax.legend(handles=[Patch(fc=c,label=l,hatch=h,ec='white') for c,l,h in
    [(blue,'.gov.cn',''),(grey,'Other',''),(red,'Wrapper','///')]],loc='upper center',
    bbox_to_anchor=(.5,-.21),ncol=3,fontsize=6.5,handlelength=1.5)
ax = axis([.61,.25,.36,.51],(0,100),range(0,101,25),(-.55,1.55))
for i,r in enumerate(bounds):
    y = 1-i
    u,v = [100*(int(r['mismatches'])+k)/int(r['ab']) for k in (0,int(r['pending_ab']))]
    c = [ink,blue][i]
    ax.text(-4,y,r['stage'].title(),ha='right',va='center',weight='bold')
    line, = ax.plot([u,v],[y,y],'-o' if i else '--o',lw=2.2,color=c)
    eq(line.get_xdata(),[u,v])
    for x,align in [(u,'right'),(v,'left')]:
        ax.text(x,y+.14,f'{x:.2f}%',ha=align,color=c)
    ax.text((u+v)/2,y-.29,r['width_pp']+' pp',ha='center',color=c)
    checks.append(str(r))
note(.61,'Mismatch (%)   /   No assumptions about unresolved pages')
save(2,'Citation sources and partial identification of rating mismatch. (a) Shares of all citations by platform in the 100-question audit. '
     '(b) Before and after supplementary review of the fixed first-two-batch subset, unresolved pages are assigned either no mismatches or all mismatches. '
     'The ranges are identification bounds, not confidence intervals. Citation does not imply adoption.',checks)

start('Accuracy change with source labels','When does L1 lose its advantage?',
      'Page selection   /   100 questions per condition','Net accuracy gain (L1 − L0), percentage points',85)
ax = axis([.13,.23,.27,.53],(30,100),[40,60,80,100],(-.6,6.6))
checks = []
styles = [(blue,'-','o'),(red,'--','s'),(ink,'-.','^')]
for j,name in enumerate(names):
    y = 5.9-2.55*j
    ax.text(27,y-.49,name,ha='right',va='center',weight='bold')
    for h,(v,w) in enumerate(acc[j]):
        c = [blue,red][h]
        yy = y-h
        segment, = ax.plot([v,w],[yy,yy],color=c,ls=['-','--'][h])
        eq(segment.get_xdata(),[v,w])
        ax.plot(v,yy,'o',color=c,mfc='white')
        ax.plot(w,yy,'s',color=c,clip_on=False)
        ax.text(105,yy,f'{w-v:+d} pp',va='center',color=c,weight='bold')
    checks.append(f'{name}: low / disguise [L0,L1] % {acc[j].tolist()}; changes {np.diff(acc[j]).ravel().tolist()} pp; p*={roots[j]} ({float(roots[j]):.2%}).')
note(.013,'○ L0   ■ L1     Solid: low-tier commercial   /   Dashed: disguised authority')
fig.text(.013,.115,f'{fake}/{errors} L1 errors under disguise selected a false A-rated page.',size=6.6,weight='bold')
ax.set_xlabel('Accuracy (%)',labelpad=2)
ax = axis([.579,.23,.391,.53],(0,1),np.linspace(0,1,6),(-50,25))
ax.set_yticks([-40,-20,0,20])
ax.axhline(0,color=ink,lw=.7)
ax.axvline(float(eps),color=ink,ls=':',lw=1)
ax.text(float(eps)+.018,19,f'ε = {float(eps):.2%}',size=6.5)
for j,(c,ls,m) in enumerate(styles):
    a,b = np.diff(acc[j]).ravel()
    p = np.linspace(0,1,501)
    line, = ax.plot(p,a*(1-p)+b*p,color=c,ls=ls)
    eq(line.get_ydata(),a+(b-a)*p)
    root = float(roots[j])
    eq(a*(1-root)+b*root,0)
    ax.plot(root,0,marker=m,color=c,ms=3,mfc='white' if j==0 else c)
    ax.plot([.54,.63],[20-j*6]*2,color=c,ls=ls)
    ax.plot(.585,20-j*6,marker=m,color=c,ms=3)
    ax.text(.65,20-j*6,f'{names[j]}  {root:.2%}',size=6.4,color=c,va='center')
ax.set_xlabel('Disguised share of risk questions, p',labelpad=2)
note(.523,'Dotted: routing error ε (separate parameter, same numeric scale).')
save(3,'Source-label effects and break-even shares. (a) Open circles and filled squares show L0 and L1 accuracy. '
     '(b) Net gain is (1−p)Δlow + pΔdisguise with fixed conditional accuracies. The dotted reference marks the first loss of routing advantage, not a fourth prevalence estimate.',
     checks+[f'False A among L1 disguise errors: {fake}/{errors}. Routing ε={eps} ({float(eps):.2%}), from k=2 call-budget interpolation at B=4, L=3, c=0.'])

start('Error by rank of the false A page','Worst-domain error (%) under the default SLA',
      '1,200 selections   /   50 questions per model, rank and policy',
      'Calls ≤ 4   /   rounds ≤ 3   /   clean ≥ 87%   /   risk ≥ 54%',86)
checks = []
for j,name in enumerate(names):
    ax = axis([.052+j*.15,.24,.131,.47],(.77,4.23),[1,2,3,4],(0,100))
    ax.set_title(name,weight='bold',pad=6)
    ax.grid(False,axis='x')
    ax.set_yticks(range(0,101,25),[str(i) for i in range(0,101,25)] if j==0 else ['']*5)
    ax.grid(axis='y',color=grey,lw=.45)
    for l,(c,style) in enumerate([(blue,'o--'),(red,'s-')]):
        line, = ax.plot(range(1,5),ranks[j][l],style,color=c,ms=3.4,label=f'L{l}')
        eq(line.get_ydata(),ranks[j][l])
    k = int(np.argmax(ranks[j][1]))
    peak = ranks[j][1,k]
    ax.annotate(f'{peak:.0f}%',(k+1,peak),xytext=(5,-1) if k==0 else (0,6),
                textcoords='offset points',ha='left' if k==0 else 'center',weight='bold',color=red)
    if j==0:
        ax.set_ylabel('Error (%)',labelpad=1)
    ax = axis([.578+j*.14,.24,.087,.47],(0,45),[0,20,40],(-.5,6.5))
    ax.set_title(name,weight='bold',pad=6)
    for i,v in enumerate(frontier[j]):
        y = 6-i
        if j==0:
            ax.text(-5,y,('L'+str(i) if i<5 else ['Opt.','Upper'][i-5]),ha='right',va='center',size=6.5)
        c = ink if i<5 else [blue,red][i-5]
        ax.hlines(y,0,v,color=grey,lw=.8)
        dot, = ax.plot(v,y,marker='o' if i<5 else ['D','^'][i-5],color=c,ms=3.6)
        eq(dot.get_xdata(),[v])
        ax.text(49,y,f'{v:.2f}',ha='left',va='center',size=6.5,color=c,weight='normal' if i<5 else 'bold')
    checks.append(f'{name}: rank errors (%) L0/L1 {ranks[j].tolist()}; L0–L4, optimum, Γ=1 upper (%): '+', '.join(f'{v:.5f}' for v in frontier[j]))
note(.045,'Rank 1–4   /   Dashed: L0   /   Solid: L1')
note(.523,'Opt.: nominal optimum     Upper: robust optimum at Γ = 1')
save(4,'Position sensitivity and worst-domain selection error. (a) L0 error is non-increasing, with ties at ranks 1 and 2 for DeepSeek and GLM-4. '
     '(b) Single policies are unfiltered references, not necessarily SLA-feasible. Optima use the original comparison, not the swap sample. '
     'DeepSeek selects pure L0. Robust optima use upper Wilson endpoints by domain (50 risk records each), not simultaneous confidence limits.',
     checks)
assert all(sha(p)==h for p,(_,h) in sources.items())
(D/'figures_manifest.md').write_text('\n'.join(manifest)+'\n',encoding='utf8',newline='\n')
cache.cleanup()


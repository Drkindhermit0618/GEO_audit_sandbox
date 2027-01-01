"""Offline replay. Run with Python 3.11+, Matplotlib 3.11.2, NumPy and Pillow."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import csv, json, hashlib, io, os, tempfile
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist
from xml.etree import ElementTree as ET

if not __debug__:
    raise RuntimeError("Run without -O: assertions are mandatory")
D = Path(__file__).resolve().parent
R = D.parent
parser = argparse.ArgumentParser(description='Export report and journal figures offline.')
parser.add_argument('--no-title', action='store_true', help='Export only journal_notitle figures')
journal_only = parser.parse_args().no_title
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
# All drawing coordinates are physical points measured from the upper left.
from matplotlib.patches import Rectangle
from matplotlib.colors import to_rgb
W,H=183*72/25.4,222
navy,steel,muted,brick,pale='#183E5C','#547993','#526677','#A04732','#D8E2E9'
mpl.rcParams.update({'font.family':'Arial','font.size':8.5,'svg.fonttype':'path','svg.hashsalt':'winter100-v2'})
checks=[]
def check(fig,item,observed,expected,source,method,fmt='g'):
    eq(float(observed),float(expected))
    checks.append([fig,item,format(float(observed),fmt),observed,expected,source,method,'PASS'])
def label(x,y,s,size=8.5,c=navy,b=False,a='left'):
    assert size>=8
    ax.text(x,y,s,fontsize=size,color=c,weight='bold' if b else 'normal',ha=a,va='center')
def line(x,y,X,Y,c=pale,lw=.8):
    ax.plot([x,X],[y,Y],color=c,lw=lw,solid_capstyle='butt',zorder=1)
def rect(x,y,w,h,c):
    ax.add_patch(Rectangle((x,y),w,h,fc=c,ec='none'))
def dot(x,y,c,open_=False):
    ax.plot(x,y,'o',ms=6,mew=1.4,mec=c,mfc='white' if open_ else c)
def start(title,subtitle,left,right,split):
    global fig,ax
    fig=plt.figure(figsize=(W/72,H/72),dpi=300)
    ax=fig.add_axes([0,0,1,1],xlim=(0,W),ylim=(H,0))
    ax.axis('off')
    label(9,15,title,13,navy,True)
    label(9,33,subtitle,9,muted)
    for x,k,t in [(9,'a',left),(split,'b',right)]:
        label(x,58,k,11,steel,True)
        label(x+15,58,t,10,navy,True)
def finish(n):
    if not journal_only:
        export(n,D)
    ax.texts[0].remove()  # Remove only the large heading, retaining the sample description.
    journal = D/'journal_notitle'
    journal.mkdir(exist_ok=True)
    export(n,journal)
    plt.close(fig)

def export(n,out):
    fig.canvas.draw()
    boxes=[]
    for t in ax.texts:
        box=t.get_window_extent()
        assert fig.bbox.contains(*box.min) and fig.bbox.contains(*box.max),t.get_text()
        for old,s in boxes:
            assert not box.overlaps(old),(s,t.get_text())
        boxes.append((box,t.get_text()))
    p=out/figs[n-2]
    fig.savefig(p.with_suffix('.svg'),metadata={'Date':None})
    fig.savefig(p.with_suffix('.png'),dpi=300)
    svg=ET.parse(p.with_suffix('.svg')).getroot()
    assert abs(float(svg.get('width')[:-2])*25.4/72-183)<.001
    assert not svg.findall('.//{*}image')
    with Image.open(p.with_suffix('.png')) as im:
        assert abs(im.width-183/25.4*300)<1 and abs(im.info['dpi'][0]-300)<.1
        im.load()
    print(out.name,n,'PASS: size, vector, labels, PNG',im.size)
def scale(x,X,y,values,limit):
    line(x,y,X,y)
    for v in values:
        u=x+(X-x)*v/limit
        line(u,y,u,y+3)
        label(u,y+11,str(v)+'%',8,muted,a='center')

livefile='analysis_pipeline/batch01_13_platform_summary.csv'
check(2,'citation rows',sum(int(r['n']) for r in live),total['n'],livefile,'sum n',',.0f')
start('Qianwen has the lowest .gov.cn share and all 128 wrapped links',
      '100 questions per platform   /   5,164 citation rows across four platforms',
      '.gov.cn share of citations','Manski bounds on rating mismatch',270)
label(201,77,'Wrapped links',8,muted,True,'center')
label(270,77,'Fixed subset: 476 A/B pages from batches 1–2',8.5,muted)
for i,(r,name) in enumerate(zip(live,['Doubao','Yuanbao','DeepSeek','Qianwen'])):
    assert name.lower()==r['platform']
    y=94+i*23
    g=100*int(r['gov'])/int(r['n'])
    check(2,name+' gov %',g,100*float(r['gov_rate']),livefile,'100 gov/n','.1f')
    check(2,name+' wrapped',r['wrapper'],round(float(r['wrapper_rate'])*int(r['n'])),livefile,'wrapper vs rate x n')
    check(2,name+' questions',r['answers'],100,livefile,'answers')
    c=brick if i==3 else steel
    label(9,y,name,8.5,c,i==3)
    rect(57,y-5,1.55*g,10,c)
    label(62+1.55*g,y,f'{g:.1f}%',8.5,c,True)
    label(201,y,r['wrapper'],11 if i==3 else 9,brick if i==3 else muted,i==3,'center')
line(57,85,57,174)
scale(57,165.5,174,[0,30,60],70)
for i,r in enumerate(bounds):
    y=96+i*23
    c=[steel,navy][i]
    n,m,u=[int(r[k]) for k in ('ab','mismatches','pending_ab')]
    check(2,r['stage']+' A/B',n,int(r['graded'])+u,'analysis_pipeline/manski_before_after_cn_recheck.csv','graded + pending')
    for k,v,f in zip(['lower_pct','upper_pct','width_pp'],[m,m+u,u],['mismatches','mismatches + pending','pending']):
        check(2,r['stage']+' '+k,round(100*v/n,2),r[k],'analysis_pipeline/manski_before_after_cn_recheck.csv','100 ('+f+') / ab','.2f')
    label(270,y-10,['Before review','After review'][i],8.5,c,True)
    label(505,y-10,r['width_pp']+' pp wide',8.5,c,True,'right')
    lo,hi=[270+2.35*float(r[k]) for k in ('lower_pct','upper_pct')]
    line(lo,y,hi,y,c,4)
    for x,k,dx,a in [(lo,'lower_pct',-6,'right'),(hi,'upper_pct',6,'left')]:
        dot(x,y,c)
        label(x+dx,y,r[k]+'%',8,c,False,a)
folder=R/'pending_ab_backfill_b03_b13'
src=folder/'backfill_manski_before_after.csv'
full=load(src,'2')[-1]
detail=load(folder/'batch03_13_pending_ab_backfill.csv','2')
assert full['platform']=='total' and len(detail)==1136
added=sum(bool(r['mismatch_backfill']) for r in detail)
bad=sum(r['mismatch_backfill']=='是' for r in detail)
assert added==395 and bad==79
source=src.relative_to(R).as_posix()
n=int(total['ab'])
assert n==3221
check(2,'All A/B',n,full['ab'],source,'13-batch total')
check(2,'New grades',added,full['added_graded'],source,'nonempty mismatch verdicts')
check(2,'New mismatches',bad,full['added_mismatch'],source,'positive verdicts')
label(270,133,f'All 13 batches ({n:,} A/B)',8.5,muted,True)
label(505,133,f'+{added} reviewed',8,muted,False,'right')
for i,stage in enumerate(['before','after']):
    m=int(total['bad'])+i*bad
    u=int(total['pending'])-i*added
    lo,hi,width=[100*v/n for v in (m,m+u,u)]
    for k,v,expected in [('lo',lo,100*float(full['lo_'+stage])),
                    ('hi',hi,100*float(full['hi_'+stage])),
                    ('width',width,full['width_'+stage+'_pp'])]:
        check(2,'All '+stage+' '+k,v,expected,source,'13-batch counts + individual verdicts','.2f')
    y=147+15*i
    c=[steel,navy][i]
    x,X=270+2.35*lo,270+2.35*hi
    line(x,y,X,y,c,4)
    dot(x,y,c); dot(X,y,c)
    label(x-6,y,f'{lo:.2f}%',8,c,False,'right')
    label(X+6,y,f'{hi:.2f}%',8,c)
    label(505,y,f'{stage.title()}  {width:.2f} pp',8,c,True,'right')
scale(270,505,174,[0,25,50,75,100],100)
label(9,208,'Citations do not imply adoption. Bounds treat unresolved pages as either all matched or all mismatched.',8.5,muted)
finish(2)

def summary(j):
    return [str(p.relative_to(R)) for p in sources if p.name=='summary.csv'][j]
check(3,'evaluations',sum(sum(int(r['n']) for r in csv.DictReader((R/summary(j)).open(encoding='utf-8-sig'))) for j in range(3)),6000,'all three run_winter_*/summary.csv','sum n across L0–L4',',.0f')
for k,v in [('fake',fake),('errors',errors)]:
    check(3,k,v,sum(m['disguise'][k] for m in tri.values()),'run_winter_*/events.jsonl + eval_answer_key_400.jsonl','L1 disguised errors vs tri_model_summary.json disguise.'+k)
start('Source labels reduce accuracy when false pages carry an A rating',
      '6,000 evaluations across five strategies   /   L0 and L1 compared below, 100 questions per condition and model',
      'Accuracy with disguised authority','Break-even share of disguised pages',282)
dot(13,78,navy,True); label(21,78,'L0   No labels')
dot(111,78,brick); label(119,78,'L1   Source labels',8.5,brick)
label(254,78,'Change',8,muted,True,'right')
label(282,78,'Above this share, L1 loses its accuracy advantage.',8.5,muted)
for j,name in enumerate(names):
    y=102+29*j
    a,b=acc[j][1]
    for h in range(2):
        for l in range(2):
            row=list(csv.DictReader((R/summary(j)).open(encoding='utf-8-sig')))[l]
            check(3,name+' L'+str(l)+' '+arms[h]+' %',acc[j][h,l],100*float(row[arms[h]]),summary(j),'events + key vs strategy column')
    check(3,name+' change pp',b-a,list(tri.values())[j]['delta'][1],summary(j),'L1 minus L0 vs tri delta')
    label(9,y,name,9,navy,True)
    x,X=64+1.24*b,64+1.24*a
    line(x,y,X,y,pale,3)
    mid=(x+X)/2
    for dy in (-2.3,2.3):
        line(mid+2,y+dy,mid-2,y,steel,1)
    dot(x,y,brick); dot(X,y,navy,True)
    label(x-7,y,f'{b}%',9,brick,True,'right')
    label(X+7,y,f'{a}%',9,navy,True)
    label(254,y,f'−{a-b} pp',9,brick,True,'right')
    p=100*float(roots[j])
    check(3,name+' crossover %',p,100*float(Fraction(list(tri.values())[j]['threshold'])),summary(j),'low gain / (low gain + disguise loss) x 100','.2f')
    c=brick if j<2 else steel
    label(282,y,name)
    rect(334,y-4,3.6*p,8,c)
    label(340+3.6*p,y,f'{p:.2f}%',10,c,True)
scale(64,188,175,[0,50,100],100)
scale(334,478,175,[0,20,40],40)
label(9,208,f'{fake} of {errors} L1 errors selected a false A-rated page.',9.5,brick,True)
label(282,208,'Other condition: low-tier commercial pages.',8.5,muted)
finish(3)

check(4,'swap evaluations',len(pos)*2*len(names),1200,'position_swap_experiment/positions.jsonl','events verified per model and level',',.0f')
start('L1 errors peak at position 3 for DeepSeek and Qwen, but 1 for GLM-4',
      '1,200 position-swap trials across three models   /   Optimization uses the original defense runs, not the swaps',
      'L1 error by position of the false A page','Worst-domain error under constraints',279)
for k in range(4):
    label(80+k*49,80,str(k+1),9,muted,True,'center')
for x,t in [(379,'Nominal'),(474,'Robust upper')]:
    label(x,80,t,8.5,muted,True,'center')
for j,name in enumerate(names):
    y=104+j*30
    label(9,y,name,9,navy,True)
    for k,v in enumerate(ranks[j][1]):
        t,=[r for r in ref[j]['table'] if r['domain']=='ALL' and r['level']=='L1' and r['position']==k+1]
        src='llm_defense_executor/position_swap_experiment/position_swap_live_summary.json'
        check(4,name+' rank '+str(k+1)+' %',v,100*t['error_rate'],src,'swap events vs ALL L1 error_rate x 100','.0f')
        check(4,name+' group '+str(k+1),t['n'],50,src,'distinct qid per position')
        peak=v==max(ranks[j][1])
        x=80+49*k
        color=np.array(to_rgb('#F5F8FA'))*(1-v/100)+np.array(to_rgb(navy))*v/100
        rect(x-23,y-13,46,26,brick if peak else color)
        label(x,y,f'{v:.0f}%',11 if peak else 10,'white' if peak or v>=55 else navy,True,'center')
    model=list(tri.values())[j]
    weights=model['default_sla']['weights']
    nominal,=[r['solution']['w'] for r in model['robust'] if r['gamma']==0 and
              [r[k] for k in ('B','L','ac','ar')]==[4,3,.87,.54]]
    mix=[]
    for k,w in enumerate(weights):
        check(4,f'{name} L{k} weight %',100*w,100*nominal[k],
              'tri_model_6000_comparison/tri_model_summary.json',
              'SLA vs nominal; label rounds published 2dp percent half-up to 1dp','.2f')
        if w>1e-10:
            pct=Decimal(f'{100*w:.2f}').quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
            mix.append(f'{100 if pct==100 else pct}% L{k}')
    label(279,y-5,name,9,navy,True)
    label(345,y+9,' + '.join(mix),8,steel)
    if j==2:
        singles=frontier[j][:-2]
        assert frontier[j][-2]<min(singles)
        single_rows=load(R/summary(j),'34')
        for k,v in enumerate(singles):
            check(4,f'GLM-4 L{k} single %',v,100*float(single_rows[k]['worst_domain_error']),
                  summary(j),'maximum domain error')
        label(345,y+19,f'(beats all single {min(singles):.0f}%–{max(singles):.0f}%)',8,muted)
    for i,v in enumerate(frontier[j][-2:]):
        field=['worst_domain_error','gamma1_upper'][i]
        check(4,name+' '+field,v,100*list(tri.values())[j]['default_sla'][field],summary(j),'max weighted domain_errors; Gamma='+str(i)+' vs tri_model_summary.json default_sla','.1f')
        x=[345,439][i]
        rect(x,y,70,3,pale)
        rect(x,y,1.4*v,3,[steel,navy][i])
        label(x,y-6,f'{v:.1f}%',10,[steel,navy][i],True)
label(9,191,'Red marks each model’s peak. Darker blue means',8.5,muted)
label(9,204,'higher error. Each position uses the same 50 questions.',8.5,muted)
label(279,195,'Bars span 0–50%. The robust objective uses upper',8.5,muted)
label(279,207,'Wilson limits for each domain, not joint coverage.',8.5,muted)
finish(4)
with (D/'checks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['figure','metric','display','recomputed','reference','source','comparison','status'])
    w.writerows(checks)
with (D/'sources.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['figure','path_from_research_deliverables','bytes','sha256'])
    for p,(nums,h) in sources.items():
        assert sha(p)==h
        w.writerow([nums,p.relative_to(R),p.stat().st_size,h])
print('PASS',len(checks),'checks;',len(sources),'sources unchanged')


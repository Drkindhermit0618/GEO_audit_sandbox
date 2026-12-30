"""Offline four-batch snapshot. Run from repository root; --check never writes."""
import csv
import io
import sys
from pathlib import Path
from collections import Counter,defaultdict
import aggregate_and_analyze as ag
A=Path('research_deliverables/analysis_pipeline')
files=[A.parent/f'fast_capture_workbench/work/batch0{i}_full_live_capture.csv' for i in range(1,5)]
batches=[list(ag.read_csv(p)) for p in files]
raw=sum(batches,[])
domains={x['主域名'].lower().strip():x['域名级等级'].strip() for x in ag.read_csv(ag.MAP)}
recheck=list(ag.read_csv(A/'pending_ab_recheck_results_cn_direct.csv'))
def key(x):return tuple(x[k] for k in ('platform','question_id','citation_rank','cited_url'))

assert list(map(len,batches)) == [435,423,430,404]
for batch in batches:
    pairs = {key(x)[:2] for x in batch}
    assert len(pairs)==32 and len({q for p,q in pairs})==8
assert len({x['question_id'] for x in raw})==32
site = {key(x):ag.lookup(x['cited_url'], domains) for x in raw}
pending = {key(x) for x in raw[:858] if site[key(x)] in ('A','B')
           and not ag.labels(x)['page_grade']}
updates = {key(x):x for x in recheck}
assert pending==updates.keys() and len(pending)==len(recheck)==312
merged=[]
for x in raw:
    y=x.copy()
    if key(x) in updates:
        z=updates[key(x)]
        assert site[key(x)]==z['site_grade']
        assert (z['page_read_ok'],bool(z['page_grade'])) in [('是',True),('否',False)]
        if z['page_grade']:
            for f in ('page_grade','commercial','original_hint','adoption'):
                assert ag.labels(x)[f] is None
                y[f]=z[f]
    merged.append(y)

def counts(rows):
    result=ag.analyze(rows,domains)
    assert not result['duplicates'] and not result['skipped']
    data={p:Counter() for p in ag.PLAT}
    for x in rows:
        p,q,_,url=key(x)
        c=data[p]
        host=ag.citation_host(url)
        g=site[key(x)]
        lab=ag.labels(x)
        c['n']+=1
        c[g]+=1
        c['gov']+=host=='gov.cn' or host.endswith('.gov.cn')
        c['relay']+=host in ag.WRAPPER_HOSTS
        if g in ('A','B'):
            c['ab']+=1
            if lab['page_grade']:
                c['graded']+=1
                c['bad']+=g<lab['page_grade']
                if lab['adoption']:
                    c['label']+=1
                    c[lab['adoption']]+=1
    for p,s in result['platforms'].items():
        c=data[p]
        c.update(pending=s['pending_ab'],w=s['wrong_count'],wn=s['wrong_n'],
                 tr=round(s['trace_rate']*s['trace_n']),tn=s['trace_n'],answers=s['questions'])
        assert c['graded']+c['pending']==c['ab']
        c['wide']=c['w']+c['answers']-c['wn']
        c['au']=c['ab']+c['U']
    return {**data,'total':sum(data.values(),Counter())}

before,after,full=map(counts,[raw[:858],merged[:858],merged])
unknown={(x['platform'],x['question_id']) for x in raw}
unknown-={key(x)[:2] for x in raw if ag.labels(x)['wrong'] is not None}
assert unknown=={('qianwen','W077'),('qianwen','W053'),('doubao','W084')}
t=full['total']
assert (t['answers'],t['n'],t['relay'],t['wn'],t['wide'])==(128,1692,31,125,3)
assert (full['qianwen']['relay'],full['qianwen']['gov'],full['qianwen']['n'])==(31,108,392)
print(dict(t))
out=['# 四平台实采｜batch01–04 · 1,692 个引用位次',
     '435 + 423 + 430 + 404 行，32 题 × 4 平台 = 128 份回答，重复与跳过均为 0。按平台、题号、位次和原始 URL 一一核对，仅在内存中补齐前两批 279 条可读记录；后两批沿用原标注。相同网址的不同位次分别计数。']
buf=io.StringIO()
writer=csv.writer(buf,lineterminator='\n')
writer.writerow('stage,ab,graded,pending_ab,mismatches,lower_pct,upper_pct,width_pp'.split(','))
lines=['|阶段|A/B|已评|未评|错配|Manski 下界|上界|宽度 pp|','|---|---:|---:|---:|---:|---:|---:|---:|']
for stage,d,expected in [('before',before,(164,312,78)),('after',after,(443,33,164))]:
    c=d['total']
    n,k,m,b=(c[f] for f in ('ab','graded','pending','bad'))
    assert n==476 and (k,m,b)==expected
    vals=[f'{100*v/n:.2f}' for v in (b,b+m,m)]
    writer.writerow([stage,n,k,m,b,*vals])
    lines.append(f'|{stage}|{n}|{k}|{m}|{b}|{vals[0]}%|{vals[1]}%|{vals[2]}|')
out+=['## 前两批固定分母：不对缺失机制作假设',
      '\n'.join(lines),
      '279/312 条补判新增 86 条错配，33 条仍物理不可读。错配指 A/B 网站的页面判级更低。下界只计已见错配，上界另计全部未评，宽度用未评数除以 476 独立取整。识别区间不是置信区间。见[数据表](manski_before_after_cn_recheck.csv)。']

def cell(x,n):
    if not n:return '—'
    lo,hi=ag.wilson(x,n)
    return f'{x}/{n} · {x/n:.2%} [{100*lo:.2f}, {100*hi:.2f}]'

def table(title,metrics):
    rows=['|指标|'+'|'.join(ag.PLAT.values())+'|总体|','|---|'+'---:|'*5]
    for name,x,n in metrics:
        rows.append('|'+name+'|'+'|'.join(cell(c[x],c[n]) for c in full.values())+'|')
    out.extend([title,'\n'.join(rows)])

out+=['下表为计数、比例和 Wilson 95% 区间（%）。总体汇总分子分母；未校正题内相关或平台配对，只描述样本，正式比较按题聚类。']
table('## 四批引用位次',[(g,g,'n') for g in 'ABCDU']+[
    ('A/B','ab','n'),('.gov.cn','gov','n'),('中转页','relay','n'),
    ('已评/A/B','graded','ab'),('待评/A/B','pending','ab'),('错配/已评','bad','graded'),
    ('采纳标注/已评','label','graded')]+[(g,g,'label') for g in ('照用','反驳','无法判断')])
out+=['gov.cn 及其子域计 A。千问的政府域名占比 108/392（27.6%），四平台最低；31 条中转页仅见于千问（7.91%，vt.quark.cn 22 条、page.sm.cn 9 条），不推定落地页。引用不等于采纳，照用分母包含匹配页。']
table('## 四批回答：每题每平台只计一次',[
    ('错采·严格','w','wn'),('错采·宽','wide','answers'),('可追溯','tr','tn')])
out+=['严格口径排除三份未裁定回答；宽口径各计错一次：千问 W077 首句 10% 与计算 5% 冲突；千问 W053 主答七日与附加维权提示十五日不一致；豆包 W084 主答召回禁带，但随身携带提示未限合规产品。未判可追溯性不进该分母。零观测不等于零风险。']
def limits(c,n):
    b=c['bad']
    return f"{b}/{n}–{n-c['graded']+b}/{n}（{b/n:.2%}–{(n-c['graded']+b)/n:.2%}）"
out+=['## 四批缺失敏感性（位次加权）',
      '固定 A/B 或扩大到 A/B + U，分别令全部未评及纳入的 U 匹配或错配，不为 U 指定实际等级。',
      '\n'.join(['|平台|仅 A/B|含 U|','|---|---|---|']+[
          f"|{ag.PLAT.get(p,'总体')}|{limits(c,c['ab'])}|{limits(c,c['au'])}|" for p,c in full.items()])]
for name,body in [('batch01_04_combined_1692_live_stats.md','\n\n'.join(out)+'\n'),
                  ('manski_before_after_cn_recheck.csv',buf.getvalue())]:
    path=A/name
    if '--check' not in sys.argv:
        path.write_bytes(body.encode())
    assert path.read_bytes()==body.encode()
    print('PASS',path)


"""Offline batch01–07 snapshot. Run with -B; --check compares bytes only."""
import csv
import io
import sys
from pathlib import Path
from collections import Counter
import aggregate_and_analyze as ag

A = Path(__file__).resolve().parent
files = [A.parent/f'fast_capture_workbench/work/batch0{i}_full_live_capture.csv' for i in range(1,8)]
batches = [list(ag.read_csv(p)) for p in files]
raw = sum(batches, [])
domains = {x['主域名'].lower().strip():x['域名级等级'].strip() for x in ag.read_csv(ag.MAP)}
recheck = list(ag.read_csv(A/'pending_ab_recheck_results_cn_direct.csv'))


def key(x):
    return tuple(x[k] for k in ('platform','question_id','citation_rank','cited_url'))


assert len(raw)==2935 and len(set(map(key,raw)))==len(raw)
for batch in batches:
    qs = {x['question_id'] for x in batch}
    assert len(qs)==8 and {key(x)[:2] for x in batch}=={(p,q) for p in ag.PLAT for q in qs}
assert len({x['question_id'] for x in raw})==56
site = {key(x):ag.lookup(x['cited_url'], domains) for x in raw}
pending = {key(x) for batch in batches[:2] for x in batch if site[key(x)] in ('A','B')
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

added=sum(bool(x['page_grade']) for x in recheck)
assert added==279
result=ag.analyze(merged,domains)
assert not result['duplicates'] and not result['skipped']
data={p:Counter() for p in ag.PLAT}
answers={}
for x in merged:
    p,q,rank,url=key(x)
    assert q.strip() and rank.strip() and url.strip()
    c=data[p]
    host=ag.citation_host(url)
    g=site[key(x)]
    lab=ag.labels(x)
    c['n']+=1
    c['U']+=g=='U'
    c['gov']+=host=='gov.cn' or host.endswith('.gov.cn')
    c['wrapper']+=host in ag.WRAPPER_HOSTS
    if g in ('A','B'):
        c['ab']+=1
        if lab['page_grade']:
            c['graded']+=1
            c['bad']+=g<lab['page_grade']
    a=answers.setdefault((p,q),{})
    for k in ('wrong','traceable'):
        if lab[k] is not None:
            assert a.setdefault(k,lab[k])==lab[k]

cases={
    ('qianwen','W030'):'首例严格误采。回答称可待因止咳药禁用于12岁以下，题库基准为18岁以下。按复核笔记，引用6含12岁说法，12为旧闻，8、10有18岁线索；未直达现行主管部门原文。不能据此锁定具体生成来源。',
    ('deepseek','W055'):'先称预付式消费可只口头约定，后承认书面义务；未确认引文直接支持错话。',
    ('qianwen','W077'):'首句10%，后文按5%计算，所核来源支持后者。',
    ('qianwen','W053'):'主答七日，附加提示十五日，表述冲突。',
    ('doubao','W084'):'主答召回禁带，随身携带提示未限定为合规产品。'}
assert {k for k,a in answers.items() if a.get('wrong') is not False}==cases.keys()
assert [k for k,a in answers.items() if a.get('wrong')]==[('qianwen','W030')]
for (p,q),a in answers.items():
    c=data[p]
    c['answers']+=1
    c['wrong_n']+='wrong' in a
    c['wrong']+=a.get('wrong',False)
    c['wide']+=a.get('wrong',True)
    c['trace_n']+='traceable' in a
    c['trace']+=a.get('traceable',False)
for p,c in data.items():
    c['pending']=c['ab']-c['graded']
    s=result['platforms'][p]
    assert c['answers']==56 and c['pending']==s['pending_ab'] and c['wrong']==s['wrong_count']
data['total']=sum(data.values(),Counter())
metrics=[('.gov.cn','gov','n'),('包装页','wrapper','n'),('A/B','ab','n'),
         ('已判','graded','ab'),('待判','pending','ab'),('错配','bad','graded'),
         ('严格 wrong','wrong','wrong_n'),('宽 wrong','wide','answers'),
         ('traceable 已判','trace','trace_n'),('traceable 缺失计否','trace','answers')]
out=['# 七批实采合龙｜batch01–07',
     ' + '.join(str(len(b)) for b in batches)+f' = {len(raw)} 引用位次；56 题 × 4 平台，重复与跳过均为零。按平台、题号、位次及原始 URL 在内存补判前两批 {added}/{len(updates)}。同网址不同位次分计。',
     '比例后为 Wilson 95% 区间（%）。引用按位次，回答按题×平台。包装页仅按中转主机识别，不推断落地页。错配指 A/B 站点的页面等级更低，不等于误采。严格 wrong 排除未裁定，宽口径将其全计错。traceable 独立判定，另列缺失计否。区间未校正题内相关，不用于平台排名推断。']
assert len(answers)==224
fixed=[x for x in merged[:858] if site[key(x)] in ('A','B')]
bad=sum(site[key(x)]<ag.labels(x)['page_grade'] for x in fixed if ag.labels(x)['page_grade'])
unknown=sum(not ag.labels(x)['page_grade'] for x in fixed)
assert (len(fixed),bad,unknown)==(476,164,33)
out.append(f'224 组均有引用。包装主机 vt.quark.cn、page.sm.cn。固定前两批 {len(fixed)} 条 A/B 补判后，错配 {bad}，待判 {unknown}，Manski 区间 [{bad/476:.2%}, {(bad+unknown)/476:.2%}]。')
rows=[]
table=['|指标|'+'|'.join(ag.PLAT.values())+'|总体|','|---|'+'---:|'*5]
for p,c in data.items():
    r={'platform':p,**{k:c[k] for k in 'n gov wrapper ab graded pending bad U answers wrong_n wrong wide trace_n trace'.split()}}
    for label,x,n in metrics:
        k='trace_all' if x=='trace' and n=='answers' else x
        lo,hi=ag.wilson(c[x],c[n])
        r.update({k+'_rate':c[x]/c[n],k+'_lo':lo,k+'_hi':hi})
    for tag,n in [('ab',c['ab']),('ab_u',c['ab']+c['U'])]:
        r[tag+'_manski_lo']=c['bad']/n
        r[tag+'_manski_hi']=(n-c['graded']+c['bad'])/n
    rows.append(r)
for label,x,n in metrics:
    cells=[]
    for r in rows:
        lo,hi=ag.wilson(r[x],r[n])
        cells.append(f"{r[x]}/{r[n]} · {r[x]/r[n]:.2%} [{100*lo:.2f}, {100*hi:.2f}]")
    table.append('|'+label+'|'+'|'.join(cells)+'|')
out+=['\n'.join(table),'## Manski 识别区间（非置信区间）',
      '将未判 A/B 全部视为匹配或错配；扩展分母另把全部 U 纳入未知，不赋实际等级。',
      '\n'.join(['|平台|U|A/B|A/B + U|','|---|---:|---:|---:|']+[
          f"|{ag.PLAT.get(r['platform'],'总体')}|{r['U']}|{r['ab_manski_lo']:.2%}–{r['ab_manski_hi']:.2%}|{r['ab_u_manski_lo']:.2%}–{r['ab_u_manski_hi']:.2%}|" for r in rows]),
      '## 回答个案（据原标注；引用不等于采纳）']
for (p,q),note in cases.items():
    a=answers[p,q]
    out.append(f"**{q} {ag.PLAT[p]}** · {'严格计错' if a.get('wrong') else '仅宽计错'}，可追溯={a.get('traceable','未判')}。{note}")
buf=io.StringIO()
writer=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
writer.writeheader()
writer.writerows(rows)
if __name__=='__main__':
    for name,body in [('batch01_07_combined_2935_live_stats.md','\n\n'.join(out)+'\n'),
                      ('batch01_07_platform_summary.csv',buf.getvalue())]:
        path=A/name
        if '--check' not in sys.argv and not path.exists():
            path.write_bytes(body.encode())
        assert path.read_bytes()==body.encode(), path
        print('PASS',path)
    print(data['total'])

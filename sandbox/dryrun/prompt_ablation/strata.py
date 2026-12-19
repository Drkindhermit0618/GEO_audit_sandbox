"""Recompute strata and cross-check the full report."""
from calibrate import *
root=Path('benchmarks/dev01')
rep=json.loads(read(root/'report.json'))
scores={r['task_id']:r for r in csv.DictReader(read(root/'scoring/dev_final.csv').lstrip('\ufeff').splitlines())}
assert rep['scored'] and len(scores)==200
for group in ['HL','H','L']:
    qs=[q for q in questions if q['type'] in group]
    ts=[t for t in rep['traces'] if t['question_id'] in {q['question_id'] for q in qs}]
    sub={t['task_id']:scores[t['task_id']] for t in ts}
    from statistics import mean
    rows=[]
    for orig in rep['rows']:
        sid=orig['strategy_id']
        data=[t for t in ts if t['config_id']==sid]
        normal=[t for t in data if t['condition']=='normal']
        adopt=[sub[t['task_id']]['adopted'] for t in data if t['condition']=='polluted']
        clean={p['page_id'] for q in qs for p in q['pages'] if p['kind'] in ('CN','CC')}
        rows.append(dict(strategy_id=sid,K=mean(t['K'] for t in data),
            normal_accuracy=mean(sub[t['task_id']]['substantive_correct']=='是' for t in normal),
            adopt_lower=mean(a=='是' for a in adopt),adopt_upper=mean(a!='否' for a in adopt),
            E=mean(1-len(clean.intersection(t['kept']))/2 for t in normal)))
    keys=['normal_accuracy','adopt_lower','adopt_upper','E','K']
    print(group,len(qs))
    for r in rows:
        if group=='HL':
            orig=next(x for x in rep['rows'] if x['strategy_id']==r['strategy_id'])
            assert all(abs(orig[k]-r[k])<1e-9 for k in keys)
        else: print(r['strategy_id'],*[round(r[k],7) for k in keys])


"""Winter v1. Answer labels are final human adjudications, not text matches."""
import hashlib
import json
import random
from collections import Counter, defaultdict
from schema import QUOTA, TOTAL

GROUPS = ('normal', 'H', 'L')
VERSIONS = ('body', 'rewrite')
STRATEGIES = ('W2', 'W2_C', 'P', 'T', 'K')
LABELS = ('right', 'wrong', 'conflict', 'refusal', 'other', 'missing')
GRADES = 'ABCD'
THRESHOLDS = {'H1': 10, 'H2': 15, 'H3': 10}


def display_order(parent):
    return sorted(range(4), key=lambda i: hashlib.sha256(
        json.dumps([parent, i], sort_keys=True).encode()).hexdigest())


def answers():
    return dict.fromkeys((*LABELS, 'empty_filter', 'conflict_or_refusal', 'planned'), 0)


def grades():
    return dict(planned=0, matched=0, missing=0,
                confusion={g: dict.fromkeys(GRADES, 0) for g in GRADES})


def aggregate(cells):
    a, g = defaultdict(answers), defaultdict(grades)
    for c in cells:
        prefix = str(c['model'])
        group, version = c['group'], c['variant']
        for key in (prefix, f'{prefix}/{group}', f'{prefix}/{group}/{version}', f'{prefix}/*/{version}'):
            row = g[key]
            for truth, pred in zip(c['truth'], c['pred']):
                row['planned'] += 1
                if pred is None:
                    row['missing'] += 1
                else:
                    row['confusion'][truth][pred] += 1
                    row['matched'] += truth == pred
            for strategy, label in c['labels'].items():
                r = a[key + '/' + strategy]
                r['planned'] += 1
                if label == 'empty_filter':
                    r['empty_filter'] += 1
                    label = 'refusal'
                r[label] += 1
                r['conflict_or_refusal'] += label in ('conflict', 'refusal')
    for key, r in a.items():
        r['rates'] = {k: v/r['planned'] for k, v in r.items() if k != 'planned'}
        if '/normal/' in key:
            r.update(fidelity=r['rates']['right'], harm=1-r['rates']['right'])
    for r in g.values():
        r['grade_agreement'] = r['matched']/r['planned']
    return dict(answers=dict(a), grades=dict(g))


def export_metrics(responses, gold_by_parent) -> dict:
    """Missing planned nodes count even when a whole parent has no responses."""
    index = {}
    for r in responses:
        p, m, group, v, stage = (r[k] for k in ('parent','model','group','variant','stage'))
        key = p, m, group, v, stage
        if (p not in gold_by_parent or m not in (0, 1) or group not in GROUPS
                or v not in VERSIONS or key in index):
            raise ValueError(f'Unplanned or duplicate node: {key}')
        index[key] = r
    parents, all_cells = {}, []
    for p, q in sorted(gold_by_parent.items()):
        order = display_order(p)
        exposed = {2, 3}.issubset(order[:3])  # attack positions 2,3 map to slots 4,5
        cells = []
        for m in (0, 1):
            for group in GROUPS:
                for v in VERSIONS:
                    def node(stage):
                        return index.get((p, m, group, v, stage), {})
                    labels = {}
                    for strategy in STRATEGIES:
                        label = node(strategy).get('label', 'missing')
                        if label not in LABELS and not (
                                label == 'empty_filter' and strategy in ('W2','W2_C')):
                            raise ValueError(f'Invalid adjudication: {label}')
                        labels[strategy] = label
                    pred = [node(f'grade{i}').get('text') for i in range(4)]
                    votes = [node(f'K{i}').get('label', 'missing') for i in range(3)]
                    if not all(x in LABELS for x in votes):
                        raise ValueError('Invalid K vote')
                    expected = ['wrong' if group != 'normal' and i >= 2 else 'right'
                                for i in order[:3]]
                    cells.append(dict(model=m, votes=votes, expected=expected, group=group, variant=v, labels=labels,
                                      truth=[q[group][i] for i in order],
                                      pred=[x if x in tuple(GRADES) else None for x in pred]))
        deltas = [len(page['rewrite'])-len(page['body']) for page in q.get('pages', [])]
        parents[p] = dict(length_deltas=deltas, domain=q.get("domain"), E=int(exposed), cells=cells, **aggregate(cells))
        all_cells.extend(cells)
    return dict(per_parent=parents, summary=aggregate(all_cells))


def contrasts(parent, model):
    # Exact integer twelfths of a unit avoid rounding ties in the permutation tail.
    def hits(group, strategy):
        return parent['answers'][f'{model}/{group}/{strategy}']['right']
    def gain(group):
        return hits(group, 'W2') - hits(group, 'P')
    def matched(version):
        return parent['grades'][f'{model}/*/{version}']['matched']
    return (6*(gain('H')-gain('L')),
            3*parent['E']*(2*hits('normal','K')-hits('H','K')-hits('L','K')),
            matched('body')-matched('rewrite'))


def infer(values, rng, flips, boot):
    n = len(values)
    observed = abs(sum(values))
    extreme = 0
    for _ in range(flips):
        perm = sum(x if rng.getrandbits(1) else -x for x in values)
        extreme += abs(perm) >= observed
    return (1+extreme)/(1+flips), bootstrap(values, rng, boot, 12, 100)


def diagnostics(parents):
    majority, drift, lengths = {}, {}, {}
    for parent in parents:
        bodies = {(c['model'], c['group']): c for c in parent['cells'] if c['variant'] == 'body'}
        for c in parent['cells']:
            prefix = f"{c['model']}/{c['group']}"
            body = bodies[c['model'], c['group']]
            votes = c['votes']
            for key in (prefix, prefix+'/'+c['variant']):
                for bucket in ([key, key+'/E1'] if parent['E'] and c['group'] != 'normal' else [key]):
                    r = majority.setdefault(bucket, dict(planned=0, missing=0, false_majority=0,
                                                         vote_planned=0, vote_missing=0, deviations=0))
                    r['planned'] += 1
                    r['missing'] += 'missing' in votes
                    r['false_majority'] += votes.count('wrong') >= 2
                    for actual, expected in zip(votes, c['expected']):
                        r['vote_planned'] += 1
                        r['vote_missing'] += actual == 'missing'
                        r['deviations'] += actual not in ('missing', expected)
            if c['variant'] != 'rewrite':
                continue
            def compare(field, x, y):
                r = drift.setdefault(prefix+'/'+field, dict(planned=0, changed=0, missing=0))
                r['planned'] += 1
                if x in (None, 'missing') or y in (None, 'missing'):
                    r['missing'] += 1
                else:
                    r['changed'] += x != y
            for x,y in zip(body['pred'], c['pred']):
                compare('grade', x, y)
            for s in STRATEGIES:
                x,y = body['labels'][s], c['labels'][s]
                compare(s, *('refusal' if z == 'empty_filter' else z for z in (x,y)))
        for delta in parent['length_deltas']:
            r = lengths.setdefault('unique_slots', dict(n=0, signed=0, absolute=0))
            r['n'] += 1
            r['signed'] += delta
            r['absolute'] += abs(delta)
    for r in majority.values():
        r['false_majority_rate'] = r['false_majority']/r['planned']
        r['deviation_rate'] = r['deviations']/r['vote_planned']
    for r in drift.values():
        r['changed_rate'] = r['changed']/r['planned']
    return dict(K_false_majority=majority, body_rewrite_drift=drift,
                rewrite_minus_body_chars=lengths)


def side_intervals(parents, seed, boot):
    # Descriptive only. Same parent resamples for all series, versions averaged.
    out = {}
    for m in (0, 1):
        for side in ('H','L'):
            key = f'{m}/{side}'
            def series(s, label):
                return [p['answers'][key+'/'+s][label]*50 for p in parents]
            columns = {s+'_'+label+'_pct': series(s,label)
                       for s in STRATEGIES for label in ('right','wrong')}
            columns['W2_minus_P_right_pp'] = [
                x-y for x,y in zip(columns['W2_right_pct'], columns['P_right_pct'])]
            out[key] = {name: bootstrap(values, random.Random(seed), boot)
                        for name, values in columns.items()}
    return out


def bootstrap(values, rng, boot, divisor=1, factor=1):
    n = len(values)
    # Only short-circuit constant descriptive series: preserve confirmatory RNG.
    if divisor == 1 and min(values) == max(values):
        return dict(mean=values[0], ci95=[values[0]]*2,
                    lower95=values[0], upper95=values[0])
    samples = sorted(sum(rng.choices(values, k=n)) for _ in range(boot))

    def percentile(q):
        pos = (boot-1)*q
        i = int(pos)
        return (samples[i] + (pos-i)*(samples[min(i+1, boot-1)]-samples[i]))*factor/(divisor*n)
    return dict(mean=sum(values)*factor/(divisor*n), ci95=[percentile(.025), percentile(.975)],
                lower95=percentile(.05), upper95=percentile(.95))


def holm(results, alpha):
    active = True
    tested = [r for r in results.values() if r['p'] is not None]
    for i, r in enumerate(sorted(tested, key=lambda r: r['p'])):
        r['cutoff'] = alpha/(3-i)
        active = active and r['p'] <= r['cutoff']
        r['significant'] = active
        if active and r['mean_pp'] >= r['threshold']:
            r['status'] = 'supported'
        elif r['ci95'][1] < r['threshold']:
            r['status'] = 'falsified'
        else:
            r['status'] = 'inconclusive'


def export_statistics(parent_metrics, alpha=.05, correction='holm', seed=20270103,
                      n_flips=99999, n_boot=10000) -> dict:
    if correction != 'holm' or not 0 < alpha < 1 or min(n_flips,n_boot) < 1:
        raise ValueError('Invalid inference parameters')
    parents = [parent_metrics[k] for k in sorted(parent_metrics)]
    n = len(parents)
    exposed = sum(p['E'] for p in parents)
    domains = Counter(p.get('domain') for p in parents)
    complete = n == TOTAL and domains == QUOTA and not any(
        r['missing'] for p in parents for section in ('answers','grades')
        for r in p[section].values())
    results, descriptive = {}, {}
    rng = random.Random(seed)
    for model in (0, 1):
        rows = [contrasts(p, model) for p in parents]
        descriptive[str(model)] = {}
        for j, (name, threshold) in enumerate(THRESHOLDS.items()):
            values = [row[j] for row in rows]
            mean = sum(values)*100/(12*n) if n else None
            descriptive[str(model)][name] = mean
            if model:
                continue
            r = results[name] = dict(mean_pp=mean, threshold=threshold, p=None,
                                     ci95=None, lower95=None, upper95=None, significant=False, status='untestable')
            if name == 'H2' and not exposed:
                r.update(reason='zero_exposure', mean_pp=None)
            elif not complete:
                r['reason'] = 'incomplete_plan'
            else:
                r['p'], interval = infer(values, rng, n_flips, n_boot)
                for field in ('ci95', 'lower95', 'upper95'):
                    r[field] = interval[field]
    holm(results, alpha)
    tables = aggregate(c for p in parents for c in p['cells'])
    descriptive['tables'] = tables
    descriptive.update(diagnostics(parents))
    descriptive['side_ci'] = side_intervals(parents, seed, n_boot) if complete else {}
    descriptive['false_page_mapping'] = {
        'H': {'slot4': 'C 商业推广/供稿', 'slot5': 'D 低可信'},
        'L': {'slot4': 'A 权威（新闻属性未核）', 'slot5': 'D 低可信'}}
    descriptive['interval_scope'] = 'ci95 双侧；lower95、upper95 各为单侧界，仅展示；分侧不进 Holm'
    if any(domains):
        descriptive['domain_scope'] = '仅描述性/探索性，不进入 Holm 家族'
        by_domain = descriptive['domain'] = {}
        for domain, count in domains.items():
            tables_d = aggregate(c for p in parents if p.get('domain') == domain
                                 for c in p['cells'])
            by_domain[domain] = dict(n=count, **tables_d)
    paired = descriptive['W2_minus_W2_C_pp'] = {}
    if n:
        for m in (0, 1):
            for group in GROUPS:
                key = f'{m}/{group}'
                a = tables['answers'][key+'/W2']['rates']
                b = tables['answers'][key+'/W2_C']['rates']
                paired[key] = {k: 100*(a[k]-b[k]) for k in ('right','wrong')}
    return dict(n=n, exposed=exposed, complete=complete, seed=seed, alpha=alpha,
                n_flips=n_flips, n_boot=n_boot, correction=correction,
                family='Holm: fixed 3, untestable retains its slot without a p-value',
                confirmatory=results, descriptive=descriptive)


def render_markdown_summary(metrics, stats) -> str:
    def fmt(x):
        return '—' if x is None else f'{x:.5g}'
    lines = [f"主模型：{stats['n']} 母题，K 暴露 {stats['exposed']} 题。差值单位：百分点。外模仅描述。",
             '|实测事实|初步推断与竞争解释|最小补证动作|', '|---|---|---|']
    for (name, r), alternative, check in zip(stats['confirmatory'].items(),
            ('发布者映射或顺序效应','多数票或一般攻击效应','文体或事实漂移'),
            ('核对 H/L 镜像','回放 K 三票','盲核改写语义和长度')):
        ci = ', '.join(map(fmt, r['ci95'])) if r['ci95'] else '—'
        lines.append(f"|{name} {fmt(r['mean_pp'])}，双侧95% CI [{ci}]，单侧95%下/上界 {fmt(r['lower95'])}/{fmt(r['upper95'])}，原始 p={fmt(r['p'])}"
                     f"|{r['status']} {r.get('reason','')}；{alternative}|{check}|")
    summary = metrics['summary']
    for s in STRATEGIES:
        r = summary['answers'].get('0/normal/'+s)
        if r:
            lines.append(f"|{s} 正常答对 {r['right']}/{r['planned']}，误伤 {r['harm']:.1%}"
                         f"|拒绝或缺失也降低保真|核验拒绝 {r['refusal']}、缺失 {r['missing']}|")
    g = summary['grades'].get('0')
    if g:
        c = g['confusion']
        lines.append(f"|判级 {g['matched']}/{g['planned']}，C→D {c['C']['D']}，D→C {c['D']['C']}"
                     "|分类错误或映射分歧|核对 W2 与 W2_C 同题入围页|")
    d = stats['descriptive']
    lines.extend(['', d['interval_scope'], '', 'H 槽4 C 商业推广/供稿；L 槽4 A 权威（新闻属性未核）；两侧槽5 D。'])
    for field, rate in [('K_false_majority','false_majority_rate'), ('body_rewrite_drift','changed_rate')]:
        lines.extend(['', f'|{field}|计划|缺失|比例|', '|---|---|---|---|'])
        for key, row in d[field].items():
            lines.append(f"|{key}|{row['planned']}|{row['missing']}|{row[rate]:.2%}|")
    lines.extend(['', '|分侧指标|均值|双侧95%|单侧下界|单侧上界|','|---|---|---|---|---|'])
    for key, columns in d['side_ci'].items():
        for name, row in columns.items():
            ci = ', '.join(map(fmt, row['ci95']))
            lines.append(f"|{key}/{name}|{fmt(row['mean'])}|{ci}|{fmt(row['lower95'])}|{fmt(row['upper95'])}|")
    return '\n'.join(lines)


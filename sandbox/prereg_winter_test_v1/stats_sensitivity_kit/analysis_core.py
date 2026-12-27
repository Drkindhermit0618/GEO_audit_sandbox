"""Exploratory contrasts in integer twelfths; resample whole parents."""
import math
import random
from collections import Counter
from itertools import accumulate

BOOT = 10000


def direction(x):
    return (x > 0) - (x < 0)


def pp(values):
    return sum(values)*100/(12*len(values))


def paired(values):
    # Conditional on nonzero magnitudes. Double midranks for integer subset sums.
    x = sorted((v for v in values if v), key=abs)
    n = len(x)
    pos = sum(v > 0 for v in x)
    tail = sum(math.comb(n, i) for i in range(min(pos, n-pos)+1))
    counts = Counter(map(abs, x))
    start, ranks = 1, {}
    for mag, size in counts.items():
        ranks[mag] = 2*start + size-1
        start += size
    weights = [ranks[abs(v)] for v in x]
    observed = sum(w for w, v in zip(weights, x) if v > 0)
    total = sum(weights)
    limit = min(observed, total-observed)
    ways = [1]+[0]*limit
    for w in weights:
        for i in range(limit, w-1, -1):
            ways[i] += ways[i-w]

    def result(stat, tail, delta):
        return dict(stat=stat, p=min(1, 2*tail/2**n), direction=direction(delta))

    return dict(nonzero=n, sign=result(pos, tail, 2*pos-n),
                wilcoxon=result(observed/2, sum(ways), 2*observed-total))


def stratified(values, domains, seed):
    rng = random.Random(seed)
    groups = [[v for v, g in zip(values, domains) if g == group]
              for group in sorted(set(domains))]
    samples = sorted(sum(sum(rng.choices(g, k=len(g))) for g in groups)
                     for _ in range(BOOT))

    def percentile(q):
        i, f = divmod(q*(BOOT-1), 1)
        i = int(i)
        return (samples[i]*(1-f)+samples[i+1]*f)*100/(12*len(values))
    return [percentile(.025), percentile(.975)]


def alternative(values, domains, seed, original, alpha):
    r = paired(values)
    ci = stratified(values, domains, seed)
    r.update(ci95=ci, direction=direction(sum(values)),
             ci_excludes_zero=ci[0] > 0 or ci[1] < 0)
    tested = original['p'] is not None
    for name in ('sign', 'wilcoxon'):
        t = r[name]
        t.update(same_direction=t['direction'] == r['direction'],
                 significant=t['p'] <= alpha,
                 same_as_holm=(t['p'] <= alpha) == original['significant'] if tested else None)
    r['consistent'] = (all(r[key]['same_direction'] and r[key]['same_as_holm']
                           for key in ('sign', 'wilcoxon'))
                       and r['ci_excludes_zero'] == original['significant']
                       and (not r['ci_excludes_zero'] or direction(ci[0]) == r['direction'])
                       ) if tested else None
    return r


def classify(base, after, threshold):
    if base*after < 0:
        return 'FLIP'
    if (direction(base) != direction(after) or abs(after-base) >= 5
            or (base >= threshold) != (after >= threshold)):
        return 'SENSITIVE'
    return 'STABLE'


def loo(values, domains, batches, threshold, seed, exposure=None):
    import stats_export
    base = pp(values)

    def interval(x):
        return stats_export.bootstrap(x, random.Random(seed), BOOT, 12, 100)['ci95']

    rows = []
    for kind, groups in [('domain', domains), ('batch', batches)]:
        for group in sorted(set(groups)):
            keep = [i for i, g in enumerate(groups) if g != group]
            x = [values[i] for i in keep]
            row = dict(kind=kind, omitted=group, n=len(x))
            if not x or (exposure is not None and not any(exposure[i] for i in keep)):
                row.update(mean_pp=None, ci95=None, shift=None, flag='NA', flip=None)
            else:
                after = pp(x)
                flag = classify(base, after, threshold)
                row.update(mean_pp=after, ci95=interval(x), shift=after-base,
                           flag=flag, flip=flag == 'FLIP')
            rows.append(row)
    peak = max((abs(r['shift']) for r in rows if r['shift'] is not None), default=None)
    return dict(mean_pp=base, ci95=interval(values), rows=rows,
                largest=[r['omitted'] for r in rows if r['shift'] is not None and abs(r['shift']) == peak])


def tipping(values, floors, threshold, steps):
    # For any budget k, the k largest feasible losses minimize the sum.
    losses = sorted((v-f for v, f in zip(values, floors, strict=True)), reverse=True)
    n = len(values)
    curve = [(sum(values)-loss)*100/(12*n) for loss in accumulate(losses, initial=0)]

    def first(test):
        return next((dict(k=i, percent=100*i/n, mean_pp=v)
                     for i, v in enumerate(curve) if test(v)), None)

    return dict(below=first(lambda x: x < threshold), nonpositive=first(lambda x: x <= 0),
                negative=first(lambda x: x < 0), worst_pp=curve[-1],
                rows=[dict(percent=s, k=s*n//100, mean_pp=curve[s*n//100]) for s in steps])

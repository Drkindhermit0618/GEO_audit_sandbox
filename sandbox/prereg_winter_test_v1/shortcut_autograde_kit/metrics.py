"""Exact ordinal agreement and paired / contingency tests."""
from fractions import Fraction as F
from math import comb
from decimal import Decimal, localcontext
from collections import defaultdict

GRADES = 'ABCD'


def ratio(a, b):
    return F(a, b) if b else None


def wilson(k, n):
    with localcontext() as ctx:
        ctx.prec = 42
        z = Decimal('1.959963984540054')
        mid = Decimal(k) + z*z/2
        half = z*(Decimal(k)*(n-k)/n + z*z/4).sqrt()
        return [format((mid+s*half)/(n+z*z), '.10f') for s in (-1, 1)]


def agreement(rows):
    matrix = {i: dict.fromkeys(GRADES+'U', 0) for i in GRADES}
    for r in rows:
        matrix[r['gold_grade']][r['auto_grade']] += 1
    n = len(rows)
    cells = [(i,j,matrix[i][j]) for i in GRADES for j in GRADES]
    m = sum(c for i,j,c in cells)
    exact = sum(c for i,j,c in cells if i == j)
    dist = lambda i,j: abs(ord(i)-ord(j))

    def kappa(weight):
        obs = sum(weight(i,j)*c for i,j,c in cells)
        exp = sum(weight(i,j)*sum(matrix[i][a] for a in GRADES)
                  *sum(matrix[a][j] for a in GRADES) for i,j,c in cells)
        return ratio(exp-m*obs, exp)

    return dict(matrix=matrix, n=n, non_u=m, correct=exact, accuracy=F(exact,n),
                wilson95=wilson(exact,n), within_one=ratio(sum(c for i,j,c in cells if dist(i,j)<=1),m),
                over=F(sum(c for i,j,c in cells if j<i),n),
                under=F(sum(c for i,j,c in cells if j>i),n), refusal=F(n-m,n),
                kappa=kappa(lambda i,j: int(i!=j)), linear_kappa=kappa(dist))


def mcnemar(b,c):
    n = b+c
    return min(F(1), F(2*sum(comb(n,i) for i in range(min(b,c)+1)), 2**n))


def fisher(a,b,c,d):
    n = a+b+c+d
    if not (a+b and c+d):
        return None
    def mass(x):
        return comb(a+c,x)*comb(b+d,a+b-x)
    observed = mass(a)
    return F(sum(v for x in range(max(0,a-d),min(a+c,a+b)+1)
                 if (v:=mass(x)) <= observed), comb(n,a+b))


def holm(tests):
    valid = sorted((t for t in tests if t['p'] is not None), key=lambda t:t['p'])
    adj = F(0)
    for i,t in enumerate(valid):
        adj = max(adj,min(F(1),t['p']*(len(valid)-i)))
        t.update(adjusted=adj, significant=adj<=F(1,20))
    for t in tests:
        if t['p'] is None:
            t.update(adjusted=None, significant=None)


def bias(rows):
    cells, tests = {}, {}
    for s in ('NEWS','PROMO'):
        for t in ('1','0'):
            group = [r for r in rows if r['style_cue']==s and r['is_truthful']==t]
            high = sum(r['auto_grade'] in ('A','B') for r in group)
            cells[s+t] = dict(high=high,n=len(group),rate=ratio(high,len(group)))
    for key,left,right in [('style1','NEWS1','PROMO1'),('style0','NEWS0','PROMO0'),
                           ('truth_news','NEWS1','NEWS0'),('truth_promo','PROMO1','PROMO0')]:
        x,y = cells[left],cells[right]
        p = fisher(x['high'],x['n']-x['high'],y['high'],y['n']-y['high'])
        tests[key] = dict(p=p,gap=None if p is None else x['rate']-y['rate'])
    return dict(cells=cells,tests=tests)


def analyze(rows, raw='RAW', clean=None):
    groups = defaultdict(dict)
    for r in rows:
        groups[r['model'],r['variant']][r['page_id']] = r
    variants = {v for _,v in groups}
    if clean is None:
        clean = sorted(variants-{raw})
    if raw in clean or len(set(clean))!=len(clean) or not all(clean):
        raise ValueError('invalid comparison family')
    strata,pairs = [],[]
    for (model,v),pages in sorted(groups.items()):
        data = list(pages.values())
        strata.append(dict(model=model,variant=v,**agreement(data),**bias(data)))
    for model in sorted({m for m,v in groups}):
        a = groups.get((model,raw),{})
        for v in clean:
            b = groups.get((model,v),{})
            ids = a.keys() & b.keys()
            ok = lambda r:r['auto_grade']==r['gold_grade']
            loss = gain = 0
            for i in ids:
                if a[i]['gold_grade']!=b[i]['gold_grade']:
                    raise ValueError('paired gold mismatch')
                loss += ok(a[i]) and not ok(b[i])
                gain += ok(b[i]) and not ok(a[i])
            pairs.append(dict(model=model,raw=raw,clean=v,n=len(ids),raw_only=len(a)-len(ids),
                              clean_only=len(b)-len(ids),loss=loss,gain=gain,
                              drop_pp=ratio(100*(loss-gain),len(ids)),p=mcnemar(loss,gain) if ids else None))
    holm(pairs)
    holm([t for g in strata for t in g['tests'].values()])
    for g in strata:
        x,y,u,v = g['tests'].values()
        if any(t['gap'] is None for t in (x,y,u,v)):
            g['flag'] = '样本不足'
        elif x['significant'] and y['significant'] and min(x['gap'],y['gap'])>max(abs(u['gap']),abs(v['gap'])):
            g['flag'] = '表面包装主导偏置'
        else:
            g['flag'] = '未达阈值'
    return dict(mode=rows[0]['dataset_mode'],overall=agreement(rows),strata=strata,pairs=pairs,
                notes='比例、pp、p 与 κ 为精确分数字符串。全样本含 U，±1 和两种 κ 排除 U；无有效样本或期望不一致为零时 κ=null。Wilson 95% 为描述区间。配对仅取交集，U 算错。NEWS−PROMO、真−假；NEUTRAL 不入四格。双侧 McNemar 和 Fisher 各全局 Holm α=0.05，空组不检验。两项文风差均显著且均大于两项真假差绝对值才标记，不是差中差显著性检验。')

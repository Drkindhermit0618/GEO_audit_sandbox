"""Read a single byte snapshot per role; use exact arithmetic on decision fields."""
import guard
import json
import sys
from decimal import Decimal
from fractions import Fraction as F
from functools import wraps

P = guard.PARENT
ENGINE = guard.check(P/'paper_verdict_kit', P)
for name in ('rules.py', 'render.py'):
    guard.check(ENGINE/name, P)
sys.path.insert(0, str(ENGINE))
try:
    import rules
    import render
finally:
    sys.path.pop(0)
for module in (rules, render):
    if guard.check(module.__file__, P).parent != ENGINE:
        raise ImportError('wrong verdict engine')

require = rules.require
DEFAULT = dict(blind_qa=guard.ROOT/'example/blind_qa_synthetic.json',
               mismatch=P/'domain_mismatch_kit/example/out/mismatch_summary.json',
               defense=P/'defense_pareto_kit/example/out/pareto_summary.json',
               shortcut=P/'shortcut_autograde_kit/example/out/shortcut_summary.json')


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), 'duplicate key')
    return obj


def invalid(value):
    raise ValueError(value)


def decode(raw):
    return json.loads(raw.decode('utf8'), object_pairs_hook=unique,
                      parse_float=Decimal, parse_constant=invalid)


def count(n):
    require(type(n) is int and n >= 0, 'count')
    return n


def flag(v):
    require(type(v) is bool, 'boolean')
    return v


def rows(items):
    require(type(items) is list and items, 'missing rows')
    return items


def source(fn):
    @wraps(fn)
    def read(path):
        p = guard.check(path, P)
        require(p.suffix.lower()=='.json', 'JSON only')
        raw = p.read_bytes()
        x = decode(raw)
        modes = [x[key] for key in ('mode','dataset_mode') if key in x]
        result = fn(x)
        modes += [result['mode']] if 'mode' in result else []
        require(modes and len(set(modes))==1 and modes[0] in ('SYNTHETIC','REAL'), 'mode')
        result['mode'] = modes[0]
        return result, dict(path=p.relative_to(P).as_posix(), bytes=len(raw), sha256=guard.sha(raw))
    return read


def ratio(item, total):
    k,n = count(item['k']),count(item['n'])
    require(k <= n <= total and n, 'ratio counts')
    # Display-only JSON numbers are rounded upstream; never divide those.
    rate = item['rate']
    require(type(rate) in (int,Decimal) and 0<=rate<=1 and
            abs(Decimal(rate).as_tuple().exponent)<=100 and
            abs(F(rate)-F(k,n))<=F(1,10**16), 'inconsistent displayed rate')
    return str(F(k,n))


@source
def adapt_mismatch(x):
    g = x['groups']['全量']
    n = count(g['n'])
    platforms = labels(x['config']['platforms'])
    require(len(platforms)==4 and x['config']['family']==6,'four platforms')
    pairs = set()
    significant = 0
    for t in rows(x['tests']):
        if t['metric']=='high_low':
            a,b = t['pair']
            key = frozenset((a,b))
            require(a in platforms and b in platforms and a!=b and key not in pairs, 'platform pair')
            pairs.add(key)
            holm = t['holm']
            require(holm is None or (type(holm) in (int,Decimal) and 0<=holm<=1), 'Holm p')
            yes = flag(t['significant'])
            require(yes==(holm is not None and holm<=Decimal('0.05')), 'Holm decision')
            significant += yes
    require(len(pairs)==count(x['config']['family']), 'incomplete Holm family')
    return dict(total_citations=n, significant_platform_pairs=significant,
                high_domain_low_content_rate=ratio(g['metrics']['high_low']['known'],n),
                ghost_rate=ratio(g['metrics']['ghost']['known'],n))


def labels(items):
    require(type(items) is list and all(map(rules.label,items)) and
            len(items)==len(set(items)), 'invalid labels')
    return items


@source
def adapt_defense(x):
    cliffs = rows(x['cliffs'])
    identities = [(c['model'],c['arm']) for c in cliffs]
    require(len(set(identities))==len(cliffs) and
            all(rules.label(v) for row in identities for v in row), 'model/arm')
    arms = {key:sorted(set(c['arm'] for c in cliffs if flag(c[key]))) for key in ('gate','cliff')}
    pool, = [p for p in rows(x['pareto']) if p['model'] is None and p['stratum']=='ALL']
    front = labels(pool['frontier'])
    dom = [k for k,v in pool['dominated_by'].items() if labels(v)]
    require(set(front)==set(pool['dominated_by'])-set(dom) and front, 'frontier')
    tests = [t for t in rows(x['tests']) if t['stratum']=='H' and t['metric']=='WRONG_ADOPT']
    significant = 0
    models = labels([t['model'] for t in rows(tests)])
    require(set(models)=={m for m,_ in identities}, 'incomplete H tests')
    for t in tests:
        expected = {k for m,k in identities if m==t['model']} - {x['baseline']}
        require(set(t['comparisons'])==expected, 'H comparisons')
        for c in t['comparisons'].values():
            if count(c['paired']):
                yes = flag(c['significant'])
                require(yes==(rules.exact(c['adjusted_exact'])<=F(1,20)), 'Holm')
                significant += yes
    return dict(floor_gate_pass_arms=arms['gate'], cliff_arms=arms['cliff'],
                dominated_arms=sorted(dom), pareto_frontier=sorted(front),
                significant_h_pairs=significant)


@source
def adapt_shortcut(x):
    drops = [F(0)]
    significant = 0
    seen = set()
    for c in rows(x['pairs']):
        key = (c['model'], c['raw'], c['clean'])
        require(all(map(rules.label,key)) and key not in seen and key[1]!=key[2], 'pair')
        seen.add(key)
        n = count(c['n'])
        if not n:
            require(c['drop_pp'] is None and c['significant'] is None, 'empty pair')
            continue
        v = rules.exact(c['drop_pp'],-100,100)
        a,b = count(c['loss']),count(c['gain'])
        require(a+b<=n and v==F(100*(a-b),n), 'drop mismatch')
        yes = flag(c['significant'])
        require(yes==(rules.exact(c['adjusted'])<=F(1,20)), 'Holm')
        significant += yes and v>0
        drops.append(v)
    strata = []
    for r in rows(x['strata']):
        require(r['flag'] in ('样本不足','未达阈值','表面包装主导偏置'), 'flag')
        if r['flag']=='表面包装主导偏置':
            strata.append(r['model']+'/'+r['variant'])
    return dict(significant_drop_pairs=significant,max_drop_pp=str(max(drops)),
                style_dominated_strata=sorted(labels(strata)))


@source
def adapt_blind_qa(x):
    q = x.get('result',x)
    fields = {}
    sizes = set()
    for obj in (x,q):
        for key in ('n_sampled','n'):
            if key in obj:
                sizes.add(count(obj[key]))
    for name,values in q['fields'].items():
        require(rules.label(name), 'field name')
        if 'n' in values:
            sizes.add(count(values['n']))
        scores = {}
        for metric in ('kappa','alpha'):
            v = values[metric]
            if 'n' in values and type(v) in (int,Decimal):
                require(-1<=v<=1 and abs(Decimal(v).as_tuple().exponent)<=100, 'score')
                v = str(F(v))
            scores[metric] = str(rules.exact(v,-1))
        if 'passed' in values:
            require(flag(values['passed'])==all(F(v)>=rules.GATE for v in scores.values()),
                    'inconsistent QA flag')
        fields[name] = scores
    require(fields and len(sizes)==1 and q['status'] in ('PASS','PAUSE'), 'QA')
    out = dict(fields=fields,n_sampled=sizes.pop(),status=q['status'])
    require(out['n_sampled']>0, 'empty QA')
    if 'mode' in q:
        out['mode'] = q['mode']
    return out

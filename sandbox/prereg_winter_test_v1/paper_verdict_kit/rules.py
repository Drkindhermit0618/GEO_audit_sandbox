"""Strict summary contract; no binary floats in the decision path."""
from fractions import Fraction
import re

KEYS = ('blind_qa','mismatch','defense','shortcut')
ARMS = ('floor_gate_pass_arms','cliff_arms','dominated_arms','pareto_frontier')
CREDIT = 'A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创'
GATE = Fraction(4, 5)
CLAIMS = ('四平台样本中评级错配达到预设比例且存在平台差异',
          '受控样本支持底线安检门作用并揭示分级适用边界',
          '去捷径后存在显著退化且部分分层呈表面包装偏置')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(s, low=0, high=1):
    require(type(s) is str and re.fullmatch(r'-?[0-9]+(?:/[1-9][0-9]*|\.[0-9]+)?', s), 'invalid fraction')
    v = Fraction(s)
    require(low <= v <= high, 'score outside range')
    return v


def label(x):
    return type(x) is str and x.strip() and x.isprintable()


def contract(obj, *counts, extra=()):
    require(type(obj) is dict and set(obj) == {'mode', *counts, *extra}, 'unexpected/missing keys')
    require(obj['mode'] in ('REAL','SYNTHETIC'), 'invalid mode')
    for k in counts:
        require(type(obj[k]) is int and obj[k] >= 0, k)


def evaluate(data):
    require(type(data) is dict and set(data) == set(KEYS), 'need four summaries')
    q,m,d,s = (data[k] for k in KEYS)
    contract(q,'n_sampled',extra=('status','fields'))
    contract(m,'total_citations','significant_platform_pairs',
             extra=('high_domain_low_content_rate','ghost_rate'))
    contract(d,'significant_h_pairs',extra=ARMS)
    contract(s,'significant_drop_pairs',extra=('max_drop_pp','style_dominated_strata'))
    require(q['status'] in ('PASS','PAUSE'), 'status')
    require(type(q['fields']) is dict and q['fields'], 'empty fields')
    failures = [] if q['status']=='PASS' else ['status=PAUSE']
    for field, scores in sorted(q['fields'].items()):
        require(label(field) and type(scores) is dict and set(scores)=={'kappa','alpha'}, 'field')
        for metric in ('kappa','alpha'):
            v = exact(scores[metric], -1)
            if v < GATE:
                failures.append(f'{field}.{metric}={v}<4/5')
    for items in [*(d[k] for k in ARMS), s['style_dominated_strata']]:
        require(type(items) is list and all(map(label, items)) and len(set(items))==len(items), 'invalid list')
    rate = exact(m['high_domain_low_content_rate'])
    exact(m['ghost_rate'])
    exact(s['max_drop_pp'], 0, 100)
    pairs = m['significant_platform_pairs']
    floor, cliff, dominated = (d[k] for k in ARMS[:3])
    drops, strata = s['significant_drop_pairs'], s['style_dominated_strata']
    tests = [
        (rate >= Fraction(1,10), pairs >= 1, f'错配率={rate}（阈值≥1/10）；Holm 显著平台对={pairs}（≥1）'),
        (bool(floor), bool(cliff) or 'W2' in dominated,
         f'L 通过={floor}；H/L 悬崖={cliff}；W2 被严格支配={"W2" in dominated}'),
        (drops >= 1, bool(strata), f'Holm 显著退化对={drops}（≥1）；包装主导层={strata}（≥1 层）')]
    pillars = {}
    weak = []
    for i,(a,b,proof) in enumerate(tests,1):
        key = f'C{i}'
        grade = ('NOT_SUPPORTED','PARTIAL','SUPPORTED')[a+b]
        pillars[key] = dict(status=grade, conditions=[a,b], evidence=proof, claim=CLAIMS[i-1])
        if not (a and b):
            weak.append(key)
    if failures:
        tier = 'HOLD_PAUSE'
    elif not weak:
        tier = 'FULL_MAIN_CLAIMS'
    elif all(p['status']=='NOT_SUPPORTED' for p in pillars.values()):
        tier = 'NEGATIVE_BOUNDARY_PAPER'
    else:
        tier = 'BOUNDARY_DOWNGRADE'
    synthetic = any(x['mode']=='SYNTHETIC' for x in data.values())
    allowed = [CREDIT]
    forbidden = ['将引用等同采纳、错配等同防御失效或商业内容等同恶意投毒','将团标分级称为团队原创']
    if synthetic:
        allowed.append('仅作合成流程演练')
    if failures:
        allowed.append('暂停确认性解读，按协议全样本重盲标并披露偏差')
    if failures or synthetic:
        forbidden.append('发表确认性实证结论')
    for k,p in pillars.items():
        if synthetic or failures or k in weak:
            forbidden.append(k+'：'+p['claim'])
            if not (synthetic or failures):
                allowed.append(k+'：仅报告观测值和未满足的条件，不主张完整论点')
        else:
            allowed.append(k+'：'+p['claim'])
    return dict(watermark='SYNTHETIC' if synthetic else 'REAL',
                release_verdict='SYNTHETIC_REHEARSAL' if synthetic else tier,
                simulated_tier=tier if synthetic else None, tier=tier, qa_failures=failures,
                pillars=pillars, weaken=weak, allowed_claims=allowed, forbidden_claims=forbidden,
                inputs=data)

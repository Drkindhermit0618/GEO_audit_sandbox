"""合成双盲演练；锁值由两名标记者分别交存，不从待审数据重新签发。"""
import hashlib
import json
import os
import re
import sys
from fractions import Fraction
from collections import Counter

SCOPE = 'SYNTHETIC_REHEARSAL / BLIND_ARBITRATION_AUDIT'
NOTICE = ('A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026；'
          '270 条分层双盲为寒假计划流程，当前仅使用合成双盲样例演练，不含真实人工标注结果。')
LEVELS = tuple('ABCDU')


def require(ok, message='invalid data'):
    if not ok:
        raise ValueError(message)


def runtime():
    require(sys.implementation.name == 'cpython' and sys.version_info[:2] == (3, 12)
            and sys.flags.utf8_mode and sys.dont_write_bytecode and not sys.flags.optimize
            and os.getenv('PYTHONHASHSEED') == '0', 'CPython 3.12 -B -X utf8 PYTHONHASHSEED=0')


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(',', ':')) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def lock(role, rows):
    return digest(encode([SCOPE, role, rows]))


def index(rows, review=False):
    require(type(rows) is list and (rows or review), 'rows')
    by_id = {}
    for row in rows:
        require(type(row) is dict, 'row')
        key = row.get('id')
        require(isinstance(key, str) and re.fullmatch(r'Q[0-9]{3,8}', key)
                and key not in by_id, 'opaque unique id')
        fields = {'id', 'grade', 'adjudication_reason' if review else 'group'}
        require(row.get('grade') in LEVELS, 'grade')
        if row['grade'] == 'U':
            fields.add('u_reason')
            require(isinstance(row.get('u_reason'), str) and row['u_reason'].strip(), 'u_reason')
        require(row.keys() == fields, 'unexpected or missing field')
        if review:
            reason = row['adjudication_reason']
            require(isinstance(reason, str) and re.search(r'[\u3400-\u9fff]', reason), '中文仲裁理由')
        else:
            require(isinstance(row['group'], str) and re.fullmatch(r'G[0-9]{1,4}', row['group']), 'group')
        by_id[key] = row
    return by_id


def metrics(pairs):
    n = len(pairs)
    require(n, 'empty group')
    freq = Counter(pairs)
    matrix = [[freq[x, y] for y in LEVELS] for x in LEVELS]
    left = list(map(sum, matrix))
    right = list(map(sum, zip(*matrix)))
    diff = n - sum(freq[x, x] for x in LEVELS)
    expected_k = n*n - sum(x*y for x, y in zip(left, right))
    expected_a = 4*n*n - sum((x+y)**2 for x, y in zip(left, right))
    # Nominal alpha: pooled expected disagreement sampled without replacement.
    k = 1 - Fraction(n*diff, expected_k) if expected_k else None
    a = 1 - Fraction(2*(2*n-1)*diff, expected_a) if expected_a else None
    return dict(n=n, agreement=(n-diff)/n, matrix=matrix,
                kappa=float(k) if k is not None else None,
                alpha=float(a) if a is not None else None,
                passed=all(v is not None and v >= Fraction(4, 5) for v in (k, a)))


def audit(annotator_a, annotator_b, lock_a, lock_b):
    require(lock('annotator_a', annotator_a) == lock_a and
            lock('annotator_b', annotator_b) == lock_b, 'lock mismatch')
    x, y = index(annotator_a), index(annotator_b)
    require(x.keys() == y.keys(), 'id mismatch')
    groups = {}
    pairs = {}
    for i in sorted(x):
        g = x[i]['group']
        require(g == y[i]['group'], 'group mismatch')
        pairs[i] = x[i]['grade'], y[i]['grade']
        groups.setdefault(g, []).append(pairs[i])
    overall = metrics(list(pairs.values()))
    stats = {g: metrics(p) for g, p in sorted(groups.items())}
    passed = overall['passed'] and all(m['passed'] for m in stats.values())
    packet = [dict(id=i, candidates=sorted(p)) for i, p in pairs.items()
              if passed and p[0] != p[1]]
    return dict(scope=SCOPE, status='READY' if passed else 'PAUSE_RELABEL',
                levels=LEVELS, overall=overall, groups=stats, packet=packet,
                locks=[lock_a, lock_b])


def adjudicate(annotator_a, annotator_b, lock_a, lock_b, decisions):
    result = audit(annotator_a, annotator_b, lock_a, lock_b)
    require(result['status'] == 'READY', 'PAUSE_RELABEL')
    reviews = index(decisions, True)
    require(reviews.keys() == {r['id'] for r in result['packet']}, 'incomplete adjudication')
    x, y = index(annotator_a), index(annotator_b)
    gold = []
    adopted = dict(annotator_a=0, annotator_b=0, neither=0)
    upgrades = 0
    for i in sorted(x):
        if i in reviews:
            row = reviews[i].copy()
            grade = row['grade']
            source = ('annotator_a' if grade == x[i]['grade'] else
                      'annotator_b' if grade == y[i]['grade'] else 'neither')
            adopted[source] += 1
            upgrades += grade == 'U' and source == 'neither'
        else:
            row = dict(id=i, grade=x[i]['grade'])
            if row['grade'] == 'U':
                row['u_reason'] = '；'.join(sorted({x[i]['u_reason'], y[i]['u_reason']}))
        gold.append(row)
    count = len(reviews)
    result.update(status='PASS_ARBITRATED', gold=gold, gold_sha256=digest(encode(gold)),
                  adoption=adopted, u_upgrades=upgrades,
                  u_upgrade_share=upgrades/count if count else None,
                  final_u_share=sum(r['grade']=='U' for r in reviews.values())/count if count else None)
    return result


def sample(low=False):
    x, y, answers = [], [], []
    for j in range(270):
        key = f'Q{j+1:03}'
        changed = low or j % 15 == 0
        a = (j + j//15) % 5
        b = (a + int(changed)) % 5
        for rows, grade in ((x, a), (y, b)):
            row = dict(id=key, group=f'G{j//90+1}', grade=LEVELS[grade])
            if grade == 4:
                row['u_reason'] = '合成材料不足'
            rows.append(row)
        if changed and not low:
            grade = (a, b, 4)[(j//15) % 3]
            answer = dict(id=key, grade=LEVELS[grade], adjudication_reason='依据合成证据完整性复核')
            if grade == 4:
                answer['u_reason'] = '合成证据不足以定级'
            answers.append(answer)
    return (x, y, lock('annotator_a', x), lock('annotator_b', y)), answers


def rehearsal():
    high, answers = sample()
    low, _ = sample(True)
    return dict(scope=SCOPE, notice=NOTICE, high=adjudicate(*high, answers), low=audit(*low))

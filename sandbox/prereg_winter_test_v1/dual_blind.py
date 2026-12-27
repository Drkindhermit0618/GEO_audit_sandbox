"""Offline protocol §2. Only distribute the individual blind CSVs, never the crosswalk."""
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

PLATFORMS = {'豆包', 'DeepSeek', '腾讯元宝', '千问'}
FIELDS = {'content_grade': set('ABCDU'), 'citation_exists': set('10U'),
          'visible_adoption': set('10U')}
CONTEXT = ('question', 'answer', 'page_evidence')
HEADER = ('blind_id', *CONTEXT, *FIELDS, 'evidence_sentence')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def sample(rows):
    strata = defaultdict(list)
    seen = set()
    for row in rows:
        rid = row['citation_id']
        require(isinstance(rid, str) and rid and rid == rid.strip() and rid not in seen,
                '稳定引用号为空、重复或有首尾空白')
        seen.add(rid)
        key = row['platform'], row['original_grade']
        require(key[0] in PLATFORMS and key[1] in FIELDS['content_grade'], '未知分层')
        strata[key].append(rid)
    require(len(seen) == 2160 and {p for p, _ in strata} == PLATFORMS, '须四平台共2160条')
    quotas = {k: len(v) // 8 for k, v in strata.items()}
    order = sorted(strata, key=lambda k: (-(len(strata[k]) % 8), k))
    for k in order[:270 - sum(quotas.values())]:
        quotas[k] += 1
    chosen = []
    for k in sorted(strata):
        chosen.extend(sorted(strata[k], key=lambda x: (digest('winter-v1:' + x), x))[:quotas[k]])
    # Break stratum ordering and never expose source IDs in reviewer files.
    return {digest('blind:' + rid): rid for rid in sorted(chosen, key=lambda x: digest('blind:' + x))}


def masked(text, domain):
    require(isinstance(text, str) and text.strip(), '缺少问答或原页证据')
    if domain:
        text = re.sub(re.escape(domain), '[隐去]', text, flags=re.I)
    text = re.sub(r'https?://\S+|(?:[\w-]+\.)+[a-z]{2,}\b|豆包|deepseek|腾讯元宝|元宝|千问|qwen|doubao|yuanbao',
                  '[隐去]', text.strip(), flags=re.I | re.ASCII)
    return "'" + text if text.startswith(('=', '+', '-', '@')) else text


def templates(rows, directory):
    rows = list(rows)
    mapping = sample(rows)
    source = {r['citation_id']: r for r in rows}
    cards = [[bid, *(masked(source[rid][k], source[rid].get('domain')) for k in CONTEXT), '', '', '', '']
             for bid, rid in mapping.items()]
    root = Path(directory)
    root.mkdir(exist_ok=False)
    with (root / 'private.json').open('x', encoding='utf8') as out:
        json.dump(mapping, out, ensure_ascii=False)
    for reviewer in ('A', 'B'):
        with (root / (reviewer + '.csv')).open('x', newline='', encoding='utf-8-sig') as out:
            writer = csv.writer(out)
            writer.writerow(HEADER)
            writer.writerows(cards)
    return mapping


def read_sheet(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def coefficients(pairs):
    """Two complete nominal ratings per unit; U is an explicit category."""
    a, b = zip(*pairs)
    n = len(a)
    left, right = Counter(a), Counter(b)
    pooled = left + right
    d = sum(x != y for x, y in pairs)
    cross = n*n - sum(left[k]*right[k] for k in pooled)
    total = (2*n)**2 - sum(v*v for v in pooled.values())
    kappa = 1 - Fraction(d*n, cross) if cross else None
    alpha = 1 - Fraction(2*d*(2*n-1), total) if total else None
    return dict(n=n, agreement=(n-d)/n,
                kappa=None if kappa is None else float(kappa),
                alpha=None if alpha is None else float(alpha),
                passed=all(v is not None and v >= Fraction(4, 5) for v in (kappa, alpha)))


def index(rows, mapping):
    data = {}
    for row in rows:
        bid = row['blind_id']
        require(bid not in data and bid in mapping, '重复或换样')
        for k, allowed in FIELDS.items():
            require(row.get(k) in allowed, '缺失或非法标注: ' + k)
        require(isinstance(row.get('evidence_sentence'), str) and row['evidence_sentence'].strip(),
                '缺证据句')
        data[bid] = row
    require(len(data) == len(mapping) == 270, '必须全样本270条')
    return data


def review(mapping, first, second, lock_path):
    """Archive both original ratings and decision; never overwrite an earlier round."""
    a, b = index(first, mapping), index(second, mapping)
    metrics = {k: coefficients([(a[i][k], b[i][k]) for i in mapping]) for k in FIELDS}
    failed = [k for k, m in metrics.items() if not m['passed']]
    result = dict(status='PAUSE' if failed else 'PASS', fields=metrics, failed=failed,
                  action='暂停确认性解读，保留首轮，原270条全样本重盲标并披露偏差' if failed else '可交第三人仲裁')
    with Path(lock_path).open('x', encoding='utf8') as f:
        json.dump(dict(first=a, second=b, result=result), f, ensure_ascii=False)
    return result


def review_files(mapping, first, second, lock_path):
    require(not Path(first).samefile(second), '两份盲表不能指向同一文件')
    return review(mapping, read_sheet(first), read_sheet(second), lock_path)


def bounds(mapping, adjudicated):
    """Per-category hit bounds on the fixed sample, not platform population estimates."""
    data = index(adjudicated, mapping)
    result = {}
    for k, allowed in FIELDS.items():
        counts = Counter(r[k] for r in data.values())
        n, u = len(data), counts['U']
        targets = sorted(allowed - {'U'}) if k == 'content_grade' else ['1']
        result[k] = dict(n=n, U=u, hits={
            v: dict(lower=counts[v]/n, upper=(counts[v]+u)/n) for v in targets})
    return result

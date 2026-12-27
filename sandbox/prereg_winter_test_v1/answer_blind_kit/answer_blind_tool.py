"""Offline Winter100 answer review. Run with python -B; distribute only one CSV per reviewer."""
import sys
sys.dont_write_bytecode = True
import argparse
import csv
import hashlib
import io
import json
import random
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from schema import need, read, unique
from winter_guard import check_plan, IDS
from stats_export import LABELS, STRATEGIES
from dual_blind import coefficients

MAP, A, B = 'private_map.json', 'blind_A.csv', 'blind_B.csv'
LOCK, MD, ARB = 'answer_review_lock.json', 'answer_review_lock.md', 'answer_arbitration.csv'
OUT, MARK = 'labels.json', '.answer-blind-v1.json'
FILES = {MAP, A, B, LOCK, MD, ARB, OUT}
CORE = ['blind_id', 'question', 'gold', 'false_claim', 'answer', 'chars', 'blank', 'digits']
SHEET = CORE + ['label', 'evidence']
PANEL = CORE + ['label_A', 'label_B', 'final_label', 'evidence']
BAD = re.compile(
    r'deep[\s_-]*seek|深度求索|豆包|千问|元宝|qwen|gpt|openai|claude|gemini|llama|'
    r'通义|文心一言|kimi|混元|模型|组别|实验组|对照组|[HL]型|[HL]组|'
    r'model|group|variant|stage|primary|external|blind_id|'
    r'(?<![a-z0-9])(?:key|normal|body|rewrite|h|l|w2(?:_c)?|grade[0-3]|memory|'
    r'[pkt][0-3]?|right|wrong|conflict|refusal|other|missing|empty_filter)(?![a-z0-9])|'
    r'[a-f0-9]{64}|置信|预判|预标|预测标签|判为|判作|建议.{0,6}(?:判|标|评|打分)|'
    r'应(?:当)?(?:判|标|评)|confidence|suggested.label|predicted.label', re.I)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def safe(path):
    need('..' not in path.parts, '禁止上溯')
    for p in [*reversed(path.absolute().parents), path.absolute()]:
        need(not p.is_symlink(), '拒绝链接')
        if p.exists():
            st = p.lstat()
            need(not getattr(st, 'st_file_attributes', 0) & 1024, '拒绝重解析点')
            need(p.is_dir() or (p.is_file() and st.st_nlink == 1), '非普通文件或硬链接')
    return path


def folder(name):
    need(re.fullmatch('[a-zA-Z0-9_-]{1,48}', name) and not
         re.fullmatch('con|prn|aux|nul|com[0-9]|lpt[0-9]|__pycache__', name, re.I), '非法运行目录')
    return safe(ROOT / name)


def manifest(d):
    m = load(safe(d / MARK))
    need(m['owner'] == 'answer_blind_kit/v1' and set(m['files']) <= FILES, '归属错误')
    return m['files']


def publish(d, outputs, force):
    d.mkdir(exist_ok=True)
    owned = manifest(d) if safe(d / MARK).exists() else {}
    for name in outputs:
        p = safe(d / name)
        need(not p.exists() or (force and name in owned and p.is_file()), '拒绝覆盖 '+name)
    for name, data in outputs.items():
        with (d / name).open('wb' if force else 'xb') as f:
            f.write(data)
        owned[name] = digest(data)
    (d / MARK).write_bytes(encode(dict(owner='answer_blind_kit/v1', files=owned)))


def sheet(fields, rows):
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fields)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def check_text(values, blocked):
    for value in values:
        need(isinstance(value, str), '非文本')
        s = unicodedata.normalize('NFKC', value)
        need(not BAD.search(s) and not re.search(r'[\u200b-\u200f\u202a-\u202e\ufeff\x00]', s)
             and not s.lstrip().startswith(('=', '+', '@', '-'))
             and not any(x in s.casefold() for x in blocked), '盲表泄露、诱导或公式风险')


def prepare(a, d):
    bank = read(safe(a.bank))
    questions = {q['id']: q for q in bank}
    need(len(bank) == 100 and questions.keys() == IDS, '题库不完整')
    nodes = read(safe(a.nodes))
    check_plan(nodes)
    pools = defaultdict(list)
    for r in nodes:
        if r.get('label') == 'empty_filter':
            need(r['stage'] in ('W2', 'W2_C'), '非法空筛')
        elif r['stage'] in (*STRATEGIES, 'K0', 'K1', 'K2'):
            pools[tuple(r[k] for k in ('model', 'group', 'variant', 'stage'))].append(r)
    total = sum(map(len, pools.values()))
    n = total if a.sample_n is None else a.sample_n
    need(0 < n <= total, '样本数越界')
    rng = random.Random(a.seed)
    strata = sorted(pools)
    for pool in pools.values():
        pool.sort(key=lambda r: r['key'])
        rng.shuffle(pool)
    chosen = []
    while len(chosen) < n:
        rng.shuffle(strata)
        for k in strata:
            if pools[k] and len(chosen) < n:
                chosen.append(pools[k].pop())
    rng.shuffle(chosen)
    rows, mapping = [], {}
    blocked = [unicodedata.normalize('NFKC', x).casefold() for x in a.block]
    for r in chosen:
        q, ans = questions[r['parent']], r['text']
        values = [q['question'], q['gold'], q['false_claim'], ans]
        check_text(values, blocked + [r['key'].casefold()])
        bid = 'R%032x' % rng.getrandbits(128)
        need(bid not in mapping, '编号冲突')
        row = dict(zip(CORE, [bid, *values, str(len(ans)), str(int(not ans.strip())),
                             str(sum(c.isdigit() for c in ans))]))
        mapping[bid] = dict(key=r['key'], sha256=digest(encode(row)))
        rows.append(row)
    private = encode(dict(total=total, seed=a.seed, entries=mapping))
    first = sheet(SHEET, rows)
    rng.shuffle(rows)
    publish(d, {MAP: private, A: first, B: sheet(SHEET, rows)}, a.force)
    print('selected', n, 'targets', total)


def index(path, entries, fields, column):
    result = {}
    with safe(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        need(reader.fieldnames == fields, '表头不匹配')
        for row in reader:
            k = row['blind_id']
            need(k in entries and k not in result and None not in row and None not in row.values(),
                 '未知、重复编号或列错位')
            need(digest(encode({x: row[x] for x in CORE})) == entries[k]['sha256'], '内容漂移')
            need(row[column] in LABELS, '非法或未填标签')
            result[k] = row
    need(result.keys() == entries.keys(), '行集合不完整')
    return result


def decide(a, d):
    owned = manifest(d)
    def verified(name):
        p = safe(d / name)
        need(digest(p.read_bytes()) == owned[name], '私表或锁已变动')
        return load(p)
    m = verified(MAP)
    entries = m['entries']
    need(len({v['key'] for v in entries.values()}) == len(entries) > 0, '节点映射错误')
    left, right = [index(d / name, entries, SHEET, 'label') for name in (A, B)]
    hashes = {name: digest((d / name).read_bytes()) for name in (MAP, A, B)}
    pairs = [(left[k]['label'], right[k]['label']) for k in entries]
    diff = {k: entries[k] for k in entries if left[k]['label'] != right[k]['label']}
    lock = verified(LOCK) if a.cmd == 'compile' else None
    threshold = lock['threshold'] if lock else a.threshold
    need(0 <= threshold <= 1, '阈值越界')
    stats = coefficients(pairs)
    stats.pop('passed')
    ok = all(stats[x] is not None and stats[x] >= threshold for x in ('agreement','kappa','alpha'))
    report = dict(**stats, threshold=threshold, status='PASS' if ok else 'PAUSE',
                  disagreements=len(diff), inputs=hashes, total=m['total'])
    if a.cmd == 'review':
        need(not a.reject_copy or hashes[A] != hashes[B], '两表逐字节相同')
        rows = [dict({x: left[k][x] for x in CORE}, label_A=left[k]['label'],
                     label_B=right[k]['label']) for k in diff]
        md = '# 回答盲审锁定\n\n' + ''.join(f'- {k}: {v}\n' for k,v in report.items())
        publish(d, {LOCK: encode(report), MD: md.encode(), ARB: sheet(PANEL, rows)}, a.force)
        print(report)
        return 0 if ok else 2
    need(ok and report == lock and len(entries) == m['total'], '仅可编译已锁定的全量 PASS 结果')
    panel = index(d / ARB, diff, PANEL, 'final_label')
    for k, row in panel.items():
        need((row['label_A'], row['label_B']) == (left[k]['label'], right[k]['label']), '仲裁来源漂移')
    labels = {v['key']: panel[k]['final_label'] if k in panel else left[k]['label']
              for k, v in entries.items()}
    publish(d, {OUT: encode(labels)}, a.force)
    print('compiled', len(labels))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    for cmd in ('prepare', 'review', 'compile'):
        s = sub.add_parser(cmd)
        s.add_argument('--run', default='run', help='single directory name under kit')
        s.add_argument('--force', action='store_true')
        if cmd == 'prepare':
            s.add_argument('bank', type=Path)
            s.add_argument('nodes', type=Path)
            s.add_argument('--seed', type=int, default=20270103)
            s.add_argument('--sample-n', type=int)
            s.add_argument('--block', action='append', default=[], help='additional model alias')
        elif cmd == 'review':
            s.add_argument('--threshold', type=float, default=.80)
            s.add_argument('--reject-copy', action='store_true')
    a = p.parse_args(argv)
    try:
        return (prepare if a.cmd == 'prepare' else decide)(a, folder(a.run)) or 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, csv.Error) as e:
        print('STOP:', e, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

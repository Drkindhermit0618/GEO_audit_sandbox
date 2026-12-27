"""B 级原文快照：离线索引、回填和双签核对。"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import stat
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

IDS = tuple(f'W{i:03}' for i in range(1, 101))
EXT = {'.html', '.htm', '.mhtml', '.pdf', '.txt'}


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def safe(path):
    if str(path).startswith(('//', '\\\\')) or (os.name == 'nt' and ':' in str(path)[len(path.drive):]):
        raise ValueError('仅支持本地普通路径')
    for part in reversed((path, *path.parents)):
        if linked(part.lstat()):
            raise ValueError(f'拒绝链接路径：{part}')


def fingerprint(path, before):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(before, opened):
            raise ValueError('读取时文件被替换')
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
        after = os.fstat(stream.fileno())
        if (after.st_size, after.st_mtime_ns) != (before.st_size, before.st_mtime_ns):
            raise ValueError('读取时文件发生变化')
    return digest.hexdigest()


def duplicates(groups):
    return [sorted(ids) for ids in groups.values() if len(ids) > 1]


def scan(folder):
    safe(folder)
    files = defaultdict(list)
    problems = defaultdict(list)
    groups = defaultdict(set)
    rows = []
    for p in sorted(folder.iterdir(), key=lambda x: x.name):
        q = p.stem
        if q not in IDS or p.suffix.lower() not in EXT:
            continue
        info = p.lstat()
        if linked(info) or not stat.S_ISREG(info.st_mode):
            problems[q].append('拒绝链接或非常规文件')
            continue
        files[q].append(p)
    conflicts, missing, empty = {}, [], []
    for q in IDS:
        if not files[q]:
            missing.append(q)
            problems[q].append('缺少快照')
        if len(files[q]) > 1:
            conflicts[q] = [p.name for p in files[q]]
            problems[q].append('多版本冲突：' + '、'.join(conflicts[q]))
        for p in files[q]:
            info = p.lstat()
            if linked(info) or not stat.S_ISREG(info.st_mode):
                raise ValueError('快照路径发生变化')
            h = fingerprint(p, info)
            rows.append(dict(id=q, filename=p.name, sha256=h, bytes=info.st_size))
            groups[h].add(q)
            if not info.st_size:
                empty.append(q)
                problems[q].append('空快照')
    dup = duplicates(groups)
    for group in dup:
        for q in group:
            problems[q].append('跨题重复快照：' + '、'.join(group))
    unsafe = [q for q in IDS if any('拒绝' in s for s in problems[q])]
    summary = dict(archived=sum(len(files[q]) == 1 and q not in empty and q not in unsafe for q in IDS),
                   missing=missing, empty=empty, conflicts=conflicts, duplicates=dup, unsafe=unsafe)
    return rows, summary, problems


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('重复 JSON 键')
    return dict(pairs)


def read_questions(path, allow_json):
    safe(path)
    with path.open(encoding='utf-8-sig', newline='') as stream:
        if allow_json and path.suffix.lower() == '.jsonl':
            rows = [json.loads(line, object_pairs_hook=unique) for line in stream]
            if not all(isinstance(r, dict) for r in rows):
                raise ValueError('JSONL 每行必须是对象')
            return None, rows
        reader = csv.DictReader(stream, strict=True)
        keys = reader.fieldnames or []
        if len(set(keys)) != len(keys) or not {'id', 'b_review'} <= set(keys):
            raise ValueError('CSV 缺少 id、b_review 或存在重复列')
        rows = list(reader)
        if any(None in r or None in r.values() for r in rows):
            raise ValueError('CSV 列数不一致')
        return keys, rows


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', s).casefold() if c.isalnum())


def review(value, errors):
    parts = value.split('|') if isinstance(value, str) else []
    if len(parts) != 5:
        errors.append('复核须为五段')
        return None
    h, day, clause, a, b = parts
    if not re.fullmatch('[0-9a-f]{64}', h):
        errors.append('摘要格式错误')
    try:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError
    except ValueError:
        errors.append('非法日期')
    if not clause.strip():
        errors.append('条款为空')
    if not norm(a) or not norm(b) or norm(a) == norm(b):
        errors.append('审员为空或重名')
    return h if re.fullmatch('[0-9a-f]{64}', h) else None


def report(rows, hashes, summary, errors, issue):
    by_id, claimed = defaultdict(list), defaultdict(set)
    invalid = 0
    for r in rows:
        q = r.get('id')
        if q not in IDS:
            invalid += 1
            continue
        by_id[q].append(r)
        h = review(r.get('b_review'), errors[q])
        if h:
            claimed[h].add(q)
            if q in hashes and h != hashes[q]:
                errors[q].append('摘要不一致')
    for group in duplicates(claimed):
        for q in group:
            errors[q].append('跨题复用填报摘要：' + '、'.join(group))
    for q in IDS:
        if len(by_id[q]) != 1:
            errors[q].append('重复题号' if by_id[q] else '缺题')
    passed = sum(not errors[q] for q in IDS)
    ok = passed == 100 and not invalid and not issue
    lines = ['# B 级快照与双签核对报告', '', '结论：' + ('通过' if ok else '不通过'),
             f"题本 {len(rows)} 行，非法题号 {invalid}；通过 {passed}/100，未通过 {100-passed}。",
             f"唯一非空归档 {summary['archived']}，缺失 {len(summary['missing'])}，"
             f"空文件 {len(summary['empty'])}，冲突 {len(summary['conflicts'])}，"
             f"跨题重复 {len(summary['duplicates'])} 组。", issue, '',
             '|题号|核对结果|实算 SHA-256|', '|---|---|---|']
    lines.extend(f"|{q}|{'；'.join(errors[q]) or '通过'}|{hashes.get(q, '—')}|" for q in IDS)
    return '\n'.join(lines) + '\n', int(not ok)


def table(keys, rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=keys)
    writer.writeheader()
    writer.writerows(rows)
    return '\ufeff' + stream.getvalue()


def execute(a):
    outputs = [a.out]
    if a.out_json:
        outputs.append(a.out_json)
    for p in outputs:
        safe(p.parent)
        if os.path.lexists(p):
            raise FileExistsError(f'拒绝覆盖：{p}')
        if os.name == 'nt' and (':' in p.name or p.is_reserved()):
            raise ValueError('非法输出路径')
    if len(set(p.resolve() for p in outputs)) != len(outputs):
        raise ValueError('输出路径重复')
    items, summary, errors = scan(a.snap_dir)
    hashes = {r['id']: r['sha256'] for r in items if r['id'] not in summary['conflicts']}
    code = 0
    if a.cmd == 'index':
        print(json.dumps(summary, ensure_ascii=False))
        if summary['conflicts'] or summary['unsafe']:
            raise ValueError('多版本冲突或链接风险，拒绝生成清单')
        data = [table(['id', 'filename', 'sha256', 'bytes'], items)]
        if a.out_json:
            data.append(json.dumps(dict(summary=summary, snapshots=items), ensure_ascii=False, indent=2))
    elif a.cmd == 'fill-review':
        keys, rows = read_questions(a.questions, False)
        if sorted(r['id'] for r in rows) != list(IDS):
            raise ValueError('须恰含 W001–W100 各一次')
        for r in rows:
            q = r['id']
            if errors[q]:
                raise ValueError(q + '：' + '；'.join(errors[q]))
            old = r['b_review'] or '||||'
            if old.count('|') != 4:
                raise ValueError(q + '：无法无损保留后四段')
            r['b_review'] = hashes[q] + old[old.index('|'):]
        data = [table(keys, rows)]
    else:
        issue = ''
        try:
            _, rows = read_questions(a.questions, True)
        except (ValueError, csv.Error) as exc:
            rows, issue = [], '题本解析失败：' + str(exc)
        body, code = report(rows, hashes, summary, errors, issue)
        data = [body]
    created = []
    try:
        for path, content in zip(outputs, data):
            with path.open('x', encoding='utf8', newline='') as stream:
                created.append(path)
                stream.write(content)
    except Exception:
        for path in created:
            path.unlink()
        raise
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    for name, flag in [('index', '--out-csv'), ('fill-review', '--out'), ('verify', '--out-md')]:
        p = sub.add_parser(name)
        p.add_argument('--snap-dir', required=True, type=Path)
        p.add_argument(flag, dest='out', required=True, type=Path)
        if name == 'index':
            p.add_argument('--out-json', type=Path)
        else:
            p.add_argument('--questions', required=True, type=Path)
            p.set_defaults(out_json=None)
    try:
        return execute(parser.parse_args(argv))
    except (OSError, ValueError, csv.Error) as exc:
        print(f'错误：{exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

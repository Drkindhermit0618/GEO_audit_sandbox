"""Winter100 本地边界、基线与输出所有权。"""
import sys
events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
sys.dont_write_bytecode = True
import hashlib
import json
import os
import re
from pathlib import Path

KIT = Path(__file__).absolute().parent
ROOT = KIT.parent
BOX = ROOT.parent
sys.path.insert(0, str(ROOT))
PIN = 'ddb9e3a9da99573a203c464df17683b65fadfad950273e0d36b10003d5318f73'
MAN = '.winter-ops-v1.json'
SETS = {'status': ['status.json', 'status.md'], 'runbook': ['runbook.json', 'runbook.md', 'runbook.html'],
        'preflight': ['preflight.json', 'preflight.md']}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def safe(raw):
    p = Path(raw)
    need(str(raw).strip() and '..' not in p.parts and not str(p).startswith(('\\\\', '//'))
         and not (p.anchor and not p.is_absolute()), '路径逃逸或共享路径')
    p = p.absolute()
    need(not p.is_relative_to(BOX/'materials'/'test'), '封存区')
    for q in [*reversed(p.parents), p]:
        need(not q.name.endswith((' ', '.')) and ':' not in q.name and not q.is_reserved(), '非法路径')
        need(not q.is_symlink(), '拒绝符号链接')
        try:
            st = q.lstat()
        except FileNotFoundError:
            continue
        need(not getattr(st, 'st_file_attributes', 0) & 1024, '拒绝重解析点')
        need(q.is_dir() or (q.is_file() and st.st_nlink == 1), '非普通文件或硬链接')
    need(p.resolve() == p, '路径别名')
    return p


def walk(p):
    for q in p.iterdir():
        need(q != BOX/'materials'/'test', '拒绝扫描封存区')
        if q.is_symlink() or getattr(q.lstat(), 'st_file_attributes', 0) & 1024:
            raise ValueError('链接或重解析点')
        if q.is_dir():
            yield from walk(q)
        else:
            need(q.is_file() and q.stat().st_nlink == 1, '非普通文件')
            yield q


def workspace(raw):
    w = safe(raw)
    need(w.is_dir() and not BOX.is_relative_to(w) and not (BOX/'materials'/'test').is_relative_to(w)
         and (not w.is_relative_to(BOX) or w.is_relative_to(KIT)) and w != KIT, '请用独立工作目录')
    for _ in walk(w):
        pass
    return w


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pairs(items):
    d = dict(items)
    need(len(d) == len(items), '重复 JSON 键')
    return d


def read(p):
    return json.loads(p.read_bytes(), object_pairs_hook=pairs)


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def baseline():
    p = safe(KIT/'baseline.json')
    need(sha(p) == PIN, '基线漂移')
    return read(p)


def parent_ok():
    try:
        actual = {p.relative_to(ROOT).as_posix():sha(p)
                  for q in ROOT.iterdir() if q!=KIT
                  for p in (walk(safe(q)) if safe(q).is_dir() else [q])}
        return actual == baseline()['parent']
    except (ValueError,OSError,KeyError):
        return False


def integrity():
    ref = baseline()
    if not parent_ok():
        return False
    from suite_health_kit.run_full_suite_check import protected
    return protected()==ref['protected']


def destination(raw):
    d = safe(raw)
    need(not KIT.is_relative_to(d) and (not d.is_relative_to(BOX) or d.is_relative_to(KIT)),
         '禁止写入既有包或保护区')
    return d


def owned(d):
    m = read(safe(d/MAN))
    need(isinstance(m,dict), '清单格式')
    need(set(m) == {'tool','kind','files'} and m['tool']=='winter-ops-v1', '非本包')
    files = m['files']
    need(isinstance(files,dict) and sorted(files)==sorted(SETS[m['kind']])
         and all(re.fullmatch('[0-9a-f]{64}', h) for h in files.values()), '清单不合法')
    for k in files:
        safe(d/k)
    return files


def check_output(d, kind, force):
    if not d.exists() or not any(d.iterdir()):
        return []
    need(force, '输出非空，请换新目录')
    files = owned(d)
    need(set(files)==set(SETS[kind]) and {p.name for p in d.iterdir()}==set(files)|{MAN}
         and all(sha(d/k)==v for k,v in files.items()), '非同类输出、额外文件或已修改')
    return [*files,MAN]


def publish(d, kind, bodies, force):
    old = check_output(d, kind, force)
    d.mkdir(parents=True, exist_ok=True)
    for k in old:
        (d/k).unlink()
    hashes = {}
    for name,body in zip(SETS[kind], bodies, strict=True):
        with (d/name).open('xb') as f:
            f.write(body.encode())
        hashes[name] = sha(d/name)
    with (d/MAN).open('xb') as f:
        f.write(dump(dict(tool='winter-ops-v1',kind=kind,files=hashes)).encode())

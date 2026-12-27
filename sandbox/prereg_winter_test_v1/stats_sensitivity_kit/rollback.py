"""Offline manifest and path guards; no recursive deletion."""
import sys
events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import stat
from pathlib import Path

TITLE = '探索性稳健性附录（不替代主方案预注册检定）'
MAN = 'sensitivity.manifest.json'
ROOT = Path(__file__).absolute().parent
STEMS = ('loo', 'tipping', 'alt_tests')


def check(condition, message='invalid sensitivity manifest'):
    if not condition:
        raise ValueError(message)


def safe(path, output=False):
    p = Path(path)
    check('..' not in p.parts and not p.drive.startswith('\\')
          and not (p.drive and not p.root), 'unsafe path')
    p = p.absolute()
    if output:
        check(ROOT in p.parents, 'output must be below stats_sensitivity_kit')
    for q in [*reversed(p.parents), p]:
        if q.name:
            check(q.name == q.name.rstrip('. ') and ':' not in q.name, 'ambiguous path')
        check(not q.is_symlink(), 'symlink')
        try:
            s = q.lstat()
        except FileNotFoundError:
            continue
        check(not getattr(s, 'st_file_attributes', 0) & 1024, 'reparse point')
        check(stat.S_ISDIR(s.st_mode) or (stat.S_ISREG(s.st_mode) and s.st_nlink == 1),
              'special or linked file')
    return p


def unique(pairs):
    d = dict(pairs)
    check(len(d) == len(pairs), 'duplicate keys')
    return d


def read(path):
    return json.loads(safe(path).read_text('utf-8-sig'), object_pairs_hook=unique)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def names(stem):
    check(stem in STEMS)
    return [stem+'.'+x for x in ('json', 'md', 'tex')]


def inspect(folder, strict=False, expected=None):
    d = safe(folder, True)
    for child in d.iterdir():
        safe(child)
    m = read(d/MAN)
    stem, files = m['stem'], m['files']
    check(m == dict(title=TITLE, stem=stem, files=files))
    check(set(files) == set(names(stem)) and (not expected or stem == expected))
    if strict:
        check({p.name for p in d.iterdir()} == set(files) | {MAN}, 'foreign files')
    good = []
    for name, digest in files.items():
        check(len(digest) == 64 and all(c in '0123456789abcdef' for c in digest))
        p = d/name
        if p.is_file() and sha(p.read_bytes()) == digest:
            data = p.read_text('utf8')
            check(TITLE in data)
            if name.endswith('.json'):
                payload = read(p)
                check(payload['title'] == TITLE and payload['stem'] == stem
                      and payload['confirmatory_allowed'] is False)
            good.append(p)
        elif strict:
            raise ValueError('modified or absent: '+name)
    if strict:
        from tables import render
        check(payload['original'].keys() == payload['results'].keys() == {'H1','H2','H3'})
        for ext, text in zip(('md', 'tex'), render(payload)):
            check((d/(stem+'.'+ext)).read_bytes() == (text.rstrip()+'\n').encode(),
                  'noncanonical table')
    return good + [d/MAN]


def publish(folder, stem, data, force):
    d = safe(folder, True)
    d.mkdir(parents=True, exist_ok=True)
    if any(d.iterdir()):
        check(force, 'nonempty output')
        old = inspect(d, True, stem)
        for p in old:
            p.unlink()
    files = {}
    for name, text in zip(names(stem), data, strict=True):
        raw = (text.rstrip()+'\n').encode()
        with (d/name).open('xb') as f:
            f.write(raw)
        files[name] = sha(raw)
    with (d/MAN).open('x', encoding='utf8') as f:
        json.dump(dict(title=TITLE, stem=stem, files=files), f, ensure_ascii=False)
    inspect(d, True, stem)


def main(args=None):
    p = argparse.ArgumentParser()
    p.add_argument('--out-dir', required=True)
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args(args)
    try:
        print(TITLE)
        for path in inspect(a.out_dir):
            print('preview' if a.dry_run else 'remove', path.name)
            if not a.dry_run:
                path.unlink()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()

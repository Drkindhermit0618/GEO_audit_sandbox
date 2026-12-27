"""Offline shortcut grading audit CLI."""
import guard
from guard import ROOT, check, sha
import argparse
import csv
import json
import sys
from metrics import analyze
from render import tables

FIELDS = 'record_id page_id model variant gold_grade auto_grade style_cue is_truthful dataset_mode'.split()
ENUM = dict(gold_grade=list('ABCD'),auto_grade=list('ABCDU'),style_cue=['NEWS','PROMO','NEUTRAL'],
            is_truthful=['0','1'],dataset_mode=['SYNTHETIC','REAL'])
NAMES = ['shortcut_'+s for s in ('summary.json','tables.md','tables.tex','report.html')]
MAN = 'shortcut_manifest.json'


def unique(items):
    if len(dict(items))!=len(items):
        raise ValueError('duplicate key')
    return dict(items)


def read(path):
    p = check(path)
    with p.open(encoding='utf-8-sig',newline='') as f:
        if p.suffix.lower()=='.csv':
            reader = csv.DictReader(f,strict=True)
            headers = reader.fieldnames or []
            if len(headers)!=len(set(headers)):
                raise ValueError('duplicate header')
            rows = list(reader)
        elif p.suffix.lower()=='.jsonl':
            rows = [json.loads(line,object_pairs_hook=unique) for line in f]
        else:
            raise ValueError('expected CSV or JSONL')
    ids,keys,modes = set(),set(),set()
    for r in rows:
        if not isinstance(r,dict) or None in r:
            raise ValueError('invalid row')
        r.setdefault('dataset_mode','SYNTHETIC')
        if type(r.get('is_truthful')) is int:
            r['is_truthful'] = str(r['is_truthful'])
        for k in FIELDS:
            v = r.get(k)
            if not isinstance(v,str) or not v.strip() or not v.isprintable() or (k in ENUM and v not in ENUM[k]):
                raise ValueError('invalid '+k)
        key = (r['model'],r['variant'],r['page_id'])
        if r['record_id'] in ids or key in keys:
            raise ValueError('duplicate record or page')
        ids.add(r['record_id'])
        keys.add(key)
        modes.add(r['dataset_mode'])
    if len(modes)!=1:
        raise ValueError('empty or mixed mode')
    return rows


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,default=str)+'\n'


def manifest(meta):
    body = dict(version=1,files=meta)
    canonical = json.dumps(body,sort_keys=True,separators=(',',':')).encode()
    return dump(dict(body,self_sha256=sha(canonical))).encode()


def digest(b):
    return dict(bytes=len(b),sha256=sha(b))


def verify(out, strict=True):
    data = check(out/MAN).read_bytes()
    meta = json.loads(data)['files']
    if not isinstance(meta,dict) or set(meta)!=set(NAMES) or manifest(meta)!=data:
        raise ValueError('invalid manifest')
    matches = []
    for name in NAMES:
        p = check(out/name)
        if p.is_file() and digest(p.read_bytes())==meta[name]:
            matches.append(p)
        elif strict:
            raise ValueError('missing or altered '+name)
    return matches


def build(result,out,force=False):
    out = check(out)
    paths = [check(out/n) for n in NAMES+[MAN]]
    existing = any(p.exists() for p in paths)
    if existing:
        if not force:
            raise ValueError('output exists')
        verify(out)
    out.mkdir(exist_ok=True,parents=True)
    blobs = [s.encode() for s in (dump(result),*tables(result))]
    blobs.append(manifest(dict(zip(NAMES,map(digest,blobs)))))
    for p,b in zip(paths,blobs,strict=True):
        with p.open('wb' if existing else 'xb') as f:
            f.write(b)
    verify(out)


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd',required=True)
    for cmd in ['analyze','build','verify']:
        p = sub.add_parser(cmd)
        if cmd!='verify':
            p.add_argument('--input',required=True)
            p.add_argument('--raw-variant',default='RAW')
            p.add_argument('--clean-variants',nargs='+')
        if cmd!='analyze':
            p.add_argument('--out','--output',required=True)
        if cmd=='build':
            p.add_argument('--force',action='store_true')
    a = parser.parse_args(argv)
    try:
        if a.cmd=='verify':
            verify(check(a.out))
        else:
            clean = [v for s in a.clean_variants for v in s.split(',')] if a.clean_variants else None
            result = analyze(read(a.input),a.raw_variant,clean)
            if a.cmd=='analyze':
                print(dump(result),end='')
                return 0
            if check(a.input) in [check(a.out)/n for n in NAMES+[MAN]]:
                raise ValueError('input overlaps output')
            build(result,a.out,a.force)
        print(a.cmd,'OK')
        return 0
    except (OSError,ValueError,TypeError,KeyError,csv.Error) as e:
        print('ERROR:',e,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

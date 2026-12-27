"""Evaluate four summaries or manage a deterministic five-file publication."""
import guard
import argparse
import json
import sys
from rules import KEYS, evaluate
from render import NAMES, SUMMARY, encode, render

OUT = guard.ROOT/'example/out'


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate key')
    return obj


def read(path):
    return json.loads(guard.check(path).read_bytes().decode('utf-8'), object_pairs_hook=unique)


def verify(folder):
    folder = guard.check(folder)
    data = read(folder/SUMMARY)
    if not isinstance(data, dict):
        raise ValueError('bad summary')
    expected = render(evaluate(data.get('inputs')))
    for name, content in expected.items():
        if guard.check(folder/name).read_bytes() != content:
            raise ValueError('integrity mismatch: '+name)
    return expected


def build(folder, v, force=False):
    folder = guard.check(folder)
    targets = [guard.check(folder/n) for n in NAMES]
    existing = any(p.exists() for p in targets)
    if force:
        verify(folder)
    elif existing:
        raise ValueError('managed output exists')
    files = render(v)
    folder.mkdir(parents=True, exist_ok=True)
    for path in targets:
        with path.open('wb' if force else 'xb') as stream:
            stream.write(files[path.name])
    verify(folder)


def main(argv=None):
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest='action',required=True)
    for command in ('build','evaluate','verify'):
        sub = subs.add_parser(command)
        if command != 'verify':
            for key in KEYS:
                sub.add_argument('--'+key.replace('_','-'),required=True)
        if command != 'evaluate':
            sub.add_argument('--out',default=OUT)
        if command == 'build':
            sub.add_argument('--force',action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.action == 'verify':
            verify(args.out)
            print('verified 5/5')
        else:
            v = evaluate({k:read(getattr(args,k)) for k in KEYS})
            if args.action == 'evaluate':
                print(encode(v).decode(),end='')
            else:
                build(args.out,v,args.force)
                print('built 5/5',v['release_verdict'])
        return 0
    except (ValueError,OSError,RecursionError) as error:
        print('refused:',error,file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

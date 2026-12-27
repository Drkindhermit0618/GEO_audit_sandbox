"""CLI for in-memory adaptation and deterministic, replay-checked builds."""
import guard
import argparse
import sys
import adapters as a
from adapters import render, rules, require

OUT = guard.ROOT/'example/out'
PROV = 'bridge_provenance.json'
MAN = 'bridge_manifest.json'
NAMES = (PROV,*render.NAMES[:-1],MAN)
ERRORS = (ValueError, TypeError, LookupError, OSError, ArithmeticError, AttributeError, RecursionError)


def adapt(paths):
    inputs, sources = {}, {}
    for key in rules.KEYS:
        inputs[key],sources[key] = getattr(a,'adapt_'+key)(paths[key])
    return dict(sources=sources,inputs=inputs,verdict=rules.evaluate(inputs))


def generate(paths):
    result = adapt(paths)
    verdict = result.pop('verdict')
    files = {PROV:render.encode(result), **render.render(verdict)}
    del files[render.MANIFEST]
    manifest = dict(files={n:dict(bytes=len(b),sha256=guard.sha(b)) for n,b in files.items()})
    manifest['self_sha256'] = guard.sha(render.encode(manifest,canonical=True))
    files[MAN] = render.encode(manifest)
    return files


def targets(out):
    return {n:guard.check(guard.check(out)/n) for n in NAMES}


def verify(out):
    paths = targets(out)
    raw = {n:p.read_bytes() for n,p in paths.items()}
    sources = a.decode(raw[PROV])['sources']
    inputs = {}
    for k in rules.KEYS:
        name = sources[k]['path']
        require(not guard.Path(name).anchor,'relative provenance only')
        inputs[k] = guard.check(guard.PARENT/name,guard.PARENT)
    require(raw==generate(inputs),'source drift or modified output')
    return raw


def build(out,paths,force):
    dest = targets(out)
    if any(p.exists() for p in dest.values()):
        require(force,'output exists')
        verify(out)
    require(not set(dest.values()).intersection(guard.check(p,guard.PARENT) for p in paths.values()),
            'input collision')
    files = generate(paths)
    out.mkdir(parents=True,exist_ok=True)
    for name,p in dest.items():
        if not p.exists() or p.read_bytes()!=files[name]:
            with p.open('wb' if force else 'xb') as f:
                f.write(files[name])
    require(verify(out)==files,'readback')


def main(argv=None):
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest='action',required=True)
    for op in ('adapt','build','verify'):
        sub = subs.add_parser(op)
        if op!='verify':
            for name,default in a.DEFAULT.items():
                sub.add_argument('--'+name.replace('_','-'),type=guard.Path,default=default)
        if op!='adapt':
            sub.add_argument('--out',type=guard.Path,default=OUT)
        if op=='build':
            sub.add_argument('--force',action='store_true')
    ns = parser.parse_args(argv)
    try:
        if ns.action=='verify':
            verify(ns.out)
        else:
            paths = {k:vars(ns)[k] for k in rules.KEYS}
            if ns.action=='adapt':
                print(render.encode(adapt(paths)).decode(),end='')
                return 0
            build(ns.out,paths,ns.force)
        print(ns.action,'6/6 OK')
        return 0
    except ERRORS as exc:
        print('拒绝:',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

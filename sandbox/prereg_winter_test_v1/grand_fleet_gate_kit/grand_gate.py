"""python -B -X utf8 grand_gate.py scan | build [--force] | verify"""
import guard as g
import argparse, json, sys
import fleet_runner as f
import render as r

OUT = g.ROOT/'example/out'


def target(raw):
    d = g.check(g.ROOT/raw)
    g.need(d!=g.ROOT)
    for name in r.NAMES:
        g.check(d/name)
    return d


def verify(d):
    d = target(d)
    data = {k:(d/k).read_bytes() for k in r.NAMES}
    s = json.loads(data[r.JSON])
    expected = f.decide(s['rows'],s['core'],s['changes'],
                        s['socket_events']-sum(x['socket_events'] for x in s['rows']),
                        s['api_calls'],s['cost_cents'])
    g.need(data==r.bundle(expected),'manifest or content mismatch')
    return data


def prepare(d,force):
    d = target(d)
    if any((d/k).exists() for k in r.NAMES):
        g.need(force,'already built')
        verify(d)
    return d


def save(d,s,force=False):
    d = prepare(d,force)
    d.mkdir(parents=True,exist_ok=True)
    for k,b in r.bundle(s).items():
        with (d/k).open('wb' if force else 'xb') as out:
            out.write(b)
        g.need((d/k).read_bytes()==b)
    verify(d)


def main(argv=None,rollback=False):
    p = argparse.ArgumentParser()
    if rollback:
        p.add_argument('--dry-run',action='store_true')
    else:
        p.add_argument('cmd',choices=['scan','build','verify'])
        p.add_argument('--force',action='store_true')
    p.add_argument('--out','--output-dir',default=OUT)
    a = p.parse_args(argv)
    try:
        if rollback:
            d = target(a.out)
            for k in verify(d):
                if not a.dry_run:
                    (d/k).unlink()
                print('preview' if a.dry_run else 'removed',k)
            return 0
        if a.cmd=='verify':
            print('verified',json.loads(verify(a.out)[r.JSON])['verdict'])
            return 0
        if a.cmd=='build':
            d = prepare(a.out,a.force)
        s = f.scan()
        if a.cmd=='build':
            save(d,s,a.force)
        print(r.dump(s).decode())
        return 0 if s['verdict']=='GO' else 3
    except (ValueError,OSError,KeyError,TypeError,AttributeError,OverflowError,RecursionError) as exc:
        print('rejected:',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())


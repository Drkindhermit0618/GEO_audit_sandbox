"""Winter100 offline sensitivity appendix."""
import sys
sys.dont_write_bytecode = True
from rollback import ROOT, TITLE, check, safe, read, publish, sha, events
import argparse
import json
import math
from pathlib import Path
import analysis_core as core
from tables import render

sys.path.insert(1, str(ROOT.parent))
import schema
import stats_export as stats
import winter_cli

COMMANDS = {'leave-one-out': 'loo', 'tipping-point': 'tipping', 'alt-tests': 'alt_tests'}


def bounds(data):
    fields = winter_cli.blind.FIELDS
    check(set(data) == set(fields), 'blind dimensions')
    for key, r in data.items():
        n, u = r['n'], r['U']
        check(type(n) is type(u) is int and n > 0 and 0 <= u <= n, 'blind counts')
        check(set(r['hits']) == (fields[key]-{'U'} if key == 'content_grade' else {'1'}))
        for hit in r['hits'].values():
            lo, hi = hit['lower'], hit['upper']
            check(0 <= lo <= hi <= 1 and math.isclose(hi-lo, u/n, abs_tol=1e-12),
                  'blind interval')
    return data


def calculate(a):
    paths = {key: safe(getattr(a, key)) for key in ('bank','nodes','labels','stats')}
    bank, records = map(schema.read, (paths['bank'], paths['nodes']))
    winter_cli.guard.preflight(bank)
    winter_cli.join(records, read(paths['labels']))
    metrics = stats.export_metrics(records, {q['id']: q for q in bank})
    sibling = paths['stats'].with_name('metrics.json')
    safe(sibling)
    if sibling.exists():
        check(read(sibling) == metrics, 'metrics mismatch')
        paths['metrics'] = sibling
    s = read(paths['stats'])
    parents = metrics['per_parent']
    ids = sorted(parents)
    rows = [parents[i] for i in ids]
    domains = [p['domain'] for p in rows]
    batches = ['B'+str((int(i[1:])-1)//20+1) for i in ids]
    exposure = [p['E'] for p in rows]
    check(s['n'] == len(ids) and s['exposed'] == sum(exposure)
          and type(s['complete']) is bool and s['correction'] == 'holm'
          and 0 < s['alpha'] < 1, 'stats plan mismatch')
    check(metrics['summary'] == s['descriptive']['tables'], 'stats tables mismatch')
    out = dict(title=TITLE, stem=COMMANDS[a.cmd], complete=s['complete'],
               confirmatory_allowed=False, seal='not_verified', n=len(ids),
               exposed=sum(exposure), seed=a.seed, alpha=s['alpha'],
               original=s['confirmatory'], external_descriptive={}, results={})
    if a.cmd == 'tipping-point':
        steps = sorted({0, *map(int, a.steps.split(','))})
        check(0 <= min(steps) <= max(steps) <= 100, 'steps: 0..100')
        if a.blind_bounds:
            paths['bounds'] = safe(a.blind_bounds)
            out['blind_bounds'] = bounds(read(paths['bounds']))
    else:
        out['bootstrap_draws'] = core.BOOT
    out['source_sha256'] = {k: sha(p.read_bytes()) for k,p in paths.items()}
    for j, (h, threshold) in enumerate(stats.THRESHOLDS.items()):
        r = s['confirmatory'][h]
        x, ext = [[stats.contrasts(p, m)[j] for p in rows] for m in (0,1)]
        check(r['threshold'] == threshold and all(
            s['descriptive'][str(m)][h] == core.pp(v) for m,v in enumerate((x, ext))),
            'stats contrast mismatch')
        unavailable = j == 1 and not sum(exposure)
        check(r['mean_pp'] == (None if unavailable else core.pp(x)), 'mean mismatch')
        out['external_descriptive'][h] = None if unavailable else core.pp(ext)
        if unavailable:
            result = dict(reason='zero_exposure')
        elif a.cmd == 'leave-one-out':
            result = core.loo(x, domains, batches, threshold, a.seed, exposure if j == 1 else None)
        elif a.cmd == 'tipping-point':
            result = core.tipping(x, [(-24, -12*e, -12)[j] for e in exposure], threshold, steps)
        else:
            result = core.alternative(x, domains, a.seed, r, s['alpha'])
        out['results'][h] = result
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=TITLE)
    sub = parser.add_subparsers(dest='cmd', required=True)
    for cmd in COMMANDS:
        p = sub.add_parser(cmd)
        for key in ('bank','nodes','labels','stats','out-dir'):
            p.add_argument('--'+key, required=True, type=Path)
        p.add_argument('--force', action='store_true')
        p.add_argument('--seed', type=int, default=20270103)
        if cmd == 'tipping-point':
            p.add_argument('--steps', default='0,2,5,10,15,20')
            p.add_argument('--blind-bounds', type=Path)
    a = parser.parse_args(argv)
    try:
        dest = safe(a.out_dir, True)
        if dest.exists() and not a.force:
            check(not any(dest.iterdir()), 'nonempty output')
        result = calculate(a)
        data = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
        publish(dest, result['stem'], (data, *render(result)), a.force)
        print(TITLE, result['stem'], 'confirmatory_allowed=false', 'socket=', len(events))
    except (ValueError, OSError, TypeError, KeyError, IndexError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

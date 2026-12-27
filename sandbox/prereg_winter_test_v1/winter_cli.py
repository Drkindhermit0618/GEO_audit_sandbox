"""Offline Winter100 entry points. run accepts runner_skeleton.py flags."""
import argparse
import json
import sys
from pathlib import Path

import dual_blind as blind
import schema
import winter_guard as guard
from stats_export import STRATEGIES


def join(records, decisions):
    guard.check_plan(records)
    for r in records:
        if r.get('label') == 'empty_filter':
            schema.need(r['stage'] in ('W2','W2_C'), '非法空筛')
    targets = {r['key']: r for r in records
               if r['stage'] in (*STRATEGIES, 'K0', 'K1', 'K2')
               and r.get('label') != 'empty_filter'}
    schema.need(isinstance(decisions, dict) and decisions.keys() == targets.keys(),
                '盲裁键必须完整匹配策略和 K 三票')
    for key, row in targets.items():
        row['label'] = decisions[key]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ['run']:
        from runner_skeleton import main as execute
        execute(argv[1:])
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    sub.add_parser('run', help='题本 [--dry-run] --records-out 新文件')
    for cmd, names in {
        'guard': 'bank', 'score': 'bank records labels output',
        'sample': 'frame output', 'review': 'mapping first second lock',
        'bounds': 'mapping adjudicated'
    }.items():
        p = sub.add_parser(cmd)
        for name in names.split():
            p.add_argument(name, type=Path)
    a = parser.parse_args(argv)
    if a.cmd == 'guard':
        guard.preflight(schema.read(a.bank))
        result = dict(status='PASS', n=100)
    elif a.cmd == 'score':
        records = schema.read(a.records)
        join(records, json.loads(a.labels.read_text('utf-8-sig'), object_pairs_hook=schema.unique))
        metrics, stats, markdown = guard.checked_score(records, schema.read(a.bank))
        a.output.mkdir()
        for name, data in [('metrics', metrics), ('stats', stats)]:
            with (a.output / (name+'.json')).open('x', encoding='utf8') as out:
                json.dump(data, out, ensure_ascii=False, allow_nan=False)
        with (a.output / 'summary.md').open('x', encoding='utf8') as out:
            out.write(markdown)
        result = dict(n=stats['n'], complete=stats['complete'], nodes=len(records))
    elif a.cmd == 'sample':
        result = dict(sampled=len(blind.templates(schema.read(a.frame), a.output)))
    else:
        mapping = json.loads(a.mapping.read_text('utf8'), object_pairs_hook=schema.unique)
        schema.need(all(blind.digest('blind:'+v) == k for k,v in mapping.items()), '盲号不匹配')
        if a.cmd == 'review':
            result = blind.review_files(mapping, a.first, a.second, a.lock)
        else:
            result = blind.bounds(mapping, blind.read_sheet(a.adjudicated))
    print(json.dumps(result, ensure_ascii=False))
    return 2 if result.get('status') == 'PAUSE' or result.get('complete') is False else 0


if __name__ == '__main__':
    raise SystemExit(main())

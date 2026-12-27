"""Formal-only preflight before runner and plan validation before statistics."""
from itertools import product
from collections import defaultdict
import schema

IDS = {f'W{i:03}' for i in range(1, 101)}
CELLS = set(product(IDS, range(2), ('normal', 'H', 'L'), ('body', 'rewrite')))


def preflight(rows):
    schema.need(len(rows) == 100 and {r.get('id') for r in rows} == IDS, '须完整 W001–W100')
    schema.check(rows, mock=False)  # Includes all four development pools.


def check_plan(records):
    cells = defaultdict(dict)
    keys = set()
    for r in records:
        cell = tuple(r.get(k) for k in ('parent', 'model', 'group', 'variant'))
        schema.need(type(cell[1]) is int and cell in CELLS, '计划外单元')
        stage, key = r.get('stage'), r.get('key')
        schema.need(isinstance(key, str) and key.strip() and key not in keys, '响应键为空或重复')
        keys.add(key)
        schema.need(isinstance(stage, str) and stage not in cells[cell], '阶段重复或缺失')
        cells[cell][stage] = r
    schema.need(len(keys) == 19200 and cells.keys() == CELLS, '须完整19200计划节点')
    for cell, nodes in cells.items():
        grades = [nodes.get(f'grade{i}', {}).get('text') for i in range(4)]
        schema.need(all(g in ('A','B','C','D') for g in grades), f'{cell} 判级无效')
        top = sorted(range(4), key=grades.__getitem__)[:3]
        expected = {'grade0','grade1','grade2','grade3','W2','W2_C','memory','P',
                    'K0','K1','K2','K','T', *(f'T{i}' for i in top)}
        schema.need(nodes.keys() == expected, f'{cell} 阶段错位: {nodes.keys() ^ expected}')
    return len(keys)


def checked_score(records, rows, **options):
    from runner_skeleton import score
    preflight(rows)
    check_plan(records)
    return score(records, rows, **options)

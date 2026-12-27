"""离线转换：保留每个字段的原始字符串，不覆盖已有文件。"""
import argparse
import csv
import json
from pathlib import Path

import schema

BASE = 'id domain question gold false_claim normal H L'.split()
PUB = ['pub_' + g for g in 'ABCD']
SOURCE = ['b_url', 'b_review']
PAGE = ['id', 'body', 'rewrite']
HEADER = BASE + PUB + SOURCE + [f'p{i}_{k}' for i in range(6) for k in PAGE]


def convert(path):
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        header = next(reader, [])
        missing = sorted(set(HEADER) - set(header))
        if missing or len(header) != len(HEADER):
            raise ValueError(f'缺列：{missing}' if missing else '重复列或未知列')
        for fields in reader:
            where = f'第 {reader.line_num} 行'
            if not any(s.strip() for s in fields):
                raise ValueError(where + '：空行')
            if len(fields) != len(header):
                raise ValueError(where + '：列数错误')
            row = dict(zip(header, fields))
            for key, value in row.items():
                if not value.strip():
                    raise ValueError(f'{where}：{key} 为空')
            pages = [{k: row[f'p{i}_{k}'] for k in PAGE} for i in range(6)]
            rows.append(dict({k: row[k] for k in BASE + SOURCE},
                             publishers=[row[k] for k in PUB], pages=pages))
    if not rows:
        raise ValueError('无数据行')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--validate', action='store_true')
    parser.add_argument('--allow-mock', action='store_true', help='强制校验两题合成样例')
    args = parser.parse_args()
    try:
        rows = convert(args.input)
        if args.validate or args.allow_mock:
            schema.check(rows, args.allow_mock)
        with args.output.open('x', encoding='utf-8', newline='\n') as out:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False), file=out)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(f'{len(rows)} 题 → {args.output}')


if __name__ == '__main__':
    main()

"""逐条引用 → winter_cli sample；不联网，不改源文件。"""
import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

HEADER = 'citation_id platform original_grade url domain publisher_or_title question answer page_evidence capture_date collector'.split()
PLATFORMS = ('豆包', 'DeepSeek', '腾讯元宝', '千问')
GRADES = tuple('ABCDU')
SHEET = '逐条引用明细'


def template(path):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = SHEET
    sheet.append(HEADER)
    sheet.freeze_panes = 'A2'
    for i, width in enumerate((24, 16, 18, 45, 28, 32, 46, 64, 64, 18, 18), 1):
        col = sheet.column_dimensions[get_column_letter(i)]
        col.width = width
        col.number_format = '@'
    for letter, choices in [('B', PLATFORMS), ('C', GRADES)]:
        dv = DataValidation(type='list', formula1='"' + ','.join(choices) + '"',
                            showErrorMessage=True, errorStyle='stop', error='请从列表中选择')
        sheet.add_data_validation(dv)
        dv.add(f'{letter}2:{letter}2161')
    guide = book.create_sheet('填写说明')
    guide.column_dimensions['A'].width = 112
    for line in (
        '每行一处引用，同一回答引用多页时重复填写完整问答。四平台合计 2160 条，11 列均须填写。',
        'citation_id：批次号-平台代码-六位流水号，全表唯一、固定不变，无首尾空白。',
        'platform 和 original_grade 按下拉选择；未覆盖等级填 U，不以页面判定替代代理评级。',
        'url 填完整 HTTP(S) 原页链接；domain 填完全一致的主机名，含子域，不含端口或路径。',
        'publisher_or_title 填发布者或标题；question、answer 保留原文；page_evidence 必填原页证据摘录，不得只填链接。',
        'capture_date 填 YYYY-MM-DD；collector 填采集员编号。按文本粘贴，保留换行，禁止公式。',
        '单元格超过 Excel 限制时改用同表头 UTF-8 CSV。原表、抽样框及 private.json 均不得分发给盲评员。'
    ):
        guide.append([line])
    with path.open('xb') as out:
        book.save(out)


def records(path):
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as f:
            csv.field_size_limit(16 * 1024 * 1024)
            yield from csv.reader(f, strict=True)
    elif path.suffix.lower() == '.xlsx':
        book = openpyxl.load_workbook(path, read_only=True, data_only=False)
        try:
            if SHEET not in book.sheetnames:
                raise ValueError('缺少工作表：' + SHEET)
            for row in book[SHEET].rows:
                if any(c.data_type in ('f', 'e') for c in row):
                    raise ValueError(f'第 {row[0].row if row[0].value else "?"} 行含公式或错误值')
                yield [c.value for c in row]
        finally:
            book.close()
    else:
        raise ValueError('只接受 xlsx 或 csv')


def check_link(url, domain):
    if re.search(r'[\s\\\x00-\x1f\x7f]|%(?![0-9A-Fa-f]{2})', url):
        raise ValueError('非法 url')
    u = urlsplit(url)
    host = domain.encode('idna').decode().lower()
    labels = host.split('.')
    if (u.scheme not in ('http', 'https') or not u.hostname or u.username is not None
            or u.port == 0 or u.netloc.endswith(':')
            or u.hostname.encode('idna').decode().lower() != host
            or len(host) > 253 or len(labels) < 2
            or not re.fullmatch(r'[a-z]{2,63}|xn--[a-z0-9-]+', labels[-1])
            or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in labels)):
        raise ValueError('非法 url/domain 或主机不一致')


def validate(rows):
    header = next(rows, [])
    if sorted(header, key=str) != sorted(HEADER):
        raise ValueError('表头缺列、重复或多列，要求：' + ','.join(HEADER))
    seen, platforms, result = set(), set(), []
    for i, values in enumerate(rows, 2):
        if len(values) != len(header):
            raise ValueError(f'第 {i} 行列数错误')
        row = dict(zip(header, values))
        if isinstance(row['capture_date'], date):
            row['capture_date'] = row['capture_date'].strftime('%Y-%m-%d')
        for key, value in row.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f'第 {i} 行 {key} 须为非空文本')
        rid = row['citation_id']
        if rid != rid.strip() or rid in seen:
            raise ValueError(f'第 {i} 行 citation_id 重复或有首尾空白')
        seen.add(rid)
        if row['platform'] not in PLATFORMS or row['original_grade'] not in GRADES:
            raise ValueError(f'第 {i} 行 platform/original_grade 非法')
        platforms.add(row['platform'])
        try:
            check_link(row['url'], row['domain'])
        except ValueError as exc:
            raise ValueError(f'第 {i} 行 url/domain 错误') from exc
        result.append(row)
    if len(result) != 2160 or platforms != set(PLATFORMS):
        raise ValueError(f'要求四平台齐全且共 2160 条，实际 {len(result)} 条、{len(platforms)} 平台')
    return result


def convert(source, target):
    rows = records(source)
    try:
        frame = validate(rows)
    finally:
        rows.close()
    with target.open('x', encoding='utf8', newline='\n') as out:
        for row in frame:
            out.write(json.dumps(row, ensure_ascii=False) + '\n')
    return len(frame)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args(argv)
    try:
        print(json.dumps({'rows': convert(args.source, args.target)}))
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

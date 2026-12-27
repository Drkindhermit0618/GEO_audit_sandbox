"""离线合成验收；直接用 python -B test_citations_kit.py 运行。"""
import sys

events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


if __name__ == '__main__':
    sys.addaudithook(offline)

import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import citations_to_frame as kit
import winter_cli
import dual_blind as blind

TEMPLATE = HERE / 'platform_citations_template.xlsx'


def fixture(i):
    return [f'W-{i:06}', kit.PLATFORMS[i % 4], kit.GRADES[i % 5],
            'https://news.example.org/中文?a=1&b=2', 'news.example.org', '标题，甲',
            '=问,"原文"\n第二行', '+答 豆包 news.example.org',
            '-@'[i % 2] + '证据：“甲”\n乙', '2026-12-25', 'C01']


def invoke(fn, *args, code=0):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        status = fn(list(map(str, args))) or 0
    print(fn.__module__, *args, 'exit', status, 'stdout', out.getvalue().strip(), 'stderr=<empty>')
    if status != code:
        raise AssertionError(status)
    return json.loads(out.getvalue())


class Kit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'input.csv'
        self.dst = self.root / 'frame.jsonl'

    def csv_input(self, rows, encoding='utf8'):
        with self.src.open('w', encoding=encoding, newline='') as f:
            writer = csv.writer(f)
            writer.writerow(kit.HEADER)
            writer.writerows(rows)

    def reject(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            kit.convert(self.src, self.dst)
        self.assertFalse(self.dst.exists())

    def test_template(self):
        book = kit.openpyxl.load_workbook(TEMPLATE)
        self.assertEqual(book.sheetnames, [kit.SHEET, '填写说明'])
        sheet = book.active
        self.assertEqual(list(sheet.values), [tuple(kit.HEADER)])
        self.assertEqual(sheet.freeze_panes, 'A2')
        self.assertEqual([(str(v.sqref), v.formula1, v.showErrorMessage)
                          for v in sheet.data_validations.dataValidation],
                         [('B2:B2161', '"豆包,DeepSeek,腾讯元宝,千问"', True),
                          ('C2:C2161', '"A,B,C,D,U"', True)])
        book.close()

    def test_pipeline(self):
        book = kit.openpyxl.load_workbook(TEMPLATE)
        sheet = book.active
        for i in range(2160):
            sheet.append(fixture(i))
            sheet.cell(i + 2, 7).data_type = 's'
        source = self.root / 'filled.xlsx'
        book.save(source)
        book.close()
        self.assertEqual(invoke(kit.main, source, self.dst), {'rows': 2160})
        rows = [json.loads(x) for x in self.dst.read_text('utf8').splitlines()]
        self.assertEqual(rows, [dict(zip(kit.HEADER, fixture(i))) for i in range(2160)])
        pack = self.root / 'pack'
        cli = winter_cli.main
        self.assertEqual(invoke(cli, 'sample', self.dst, pack), {'sampled': 270})
        mapping = pack / 'private.json'
        ids = json.loads(mapping.read_text('utf8'))
        self.assertEqual(len(set(ids.values())), 270)
        a, b = pack / 'A.csv', pack / 'B.csv'
        cards = blind.read_sheet(a)
        self.assertEqual(cards, blind.read_sheet(b))
        self.assertEqual(len(cards), 270)
        self.assertEqual(set(ids), {r['blind_id'] for r in cards})
        for r in cards:
            self.assertEqual(tuple(r), blind.HEADER)
            self.assertEqual(r['question'], "'" + fixture(0)[6])
            self.assertEqual(r['answer'], "'+答 [隐去] [隐去]")
            self.assertIn(r['page_evidence'], ["'" + fixture(i)[8] for i in (0, 1)])

        def fill(path, offset=0):
            with path.open('w', newline='', encoding='utf-8-sig') as out:
                writer = csv.DictWriter(out, fieldnames=blind.HEADER)
                writer.writeheader()
                for i, card in enumerate(cards):
                    j = i + offset
                    writer.writerow(dict(card, content_grade='ABCDU'[j % 5],
                                         citation_exists='10U'[j % 3],
                                         visible_adoption='01U'[j % 3], evidence_sentence='证据句'))
        fill(a)
        fill(b)
        for status, code in [('PASS', 0), ('PAUSE', 2)]:
            lock = self.root / status
            if code:
                fill(b, 1)
            result = invoke(cli, 'review', mapping, a, b, lock, code=code)
            self.assertEqual(result['status'], status)
            self.assertEqual(json.loads(lock.read_text('utf8'))['result'], result)
        final = self.root / 'adjudicated.csv'
        fill(final)
        bounds = invoke(cli, 'bounds', mapping, final)
        self.assertEqual(bounds['content_grade']['hits']['A'], {'lower': .2, 'upper': .4})
        for key in ('citation_exists', 'visible_adoption'):
            self.assertEqual(bounds[key]['hits']['1'], {'lower': 1/3, 'upper': 2/3})

    def test_csv_and_exclusive_output(self):
        for encoding in ('utf8', 'utf-8-sig'):
            self.csv_input(map(fixture, range(2160)), encoding)
            target = self.root / encoding
            self.assertEqual(kit.convert(self.src, target), 2160)
            original = target.read_bytes()
            self.assertEqual(json.loads(original.splitlines()[0])['question'], fixture(0)[6])
            with self.assertRaises(FileExistsError):
                kit.convert(self.src, target)
            self.assertEqual(target.read_bytes(), original)

    def test_formula(self):
        self.src = self.root / 'formula.xlsx'
        book = kit.openpyxl.load_workbook(TEMPLATE)
        book.active.append(fixture(0))
        book.save(self.src)
        book.close()
        self.reject('公式')

    def test_missing_column(self):
        self.src.write_text(','.join(kit.HEADER[:-1]), 'utf8')
        self.reject('缺列')

    def test_duplicate(self):
        self.csv_input([fixture(0)] * 2)
        self.reject('重复')

    def test_count(self):
        self.csv_input(map(fixture, range(2159)))
        self.reject('2160')

    def test_missing_platform(self):
        self.csv_input(fixture(4*i) for i in range(2160))
        self.reject('四平台')

    def test_bad_fields(self):
        for index, value in [(0, ' id'), (0, 'id '), (0, ''), (1, '其他'), (2, 'AB'),
                             (3, 'ftp://news.example.org'), (4, 'example.org'),
                             (6, ''), (7, ' '), (8, '\t\n')]:
            with self.subTest(field=index, value=value):
                row = fixture(0)
                row[index] = value
                self.csv_input([row])
                self.reject(kit.HEADER[index])


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False)
    print('socket.events:', len(events), 'API=0 CNY=0.00')
    sys.exit(int(bool(events) or not result.result.wasSuccessful()))

"""只使用临时合成题本和本地字节。"""
import sys

EVENTS = []


def offline(event, args):
    if event.startswith('socket.'):
        EVENTS.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import snapshot_tool as tool

HEADER = ('id domain question gold false_claim normal H L pub_A pub_B pub_C pub_D b_url b_review'.split()
          + [f'p{i}_{k}' for i in range(6) for k in ('id', 'body', 'rewrite')])
TAIL = '|2024-02-29| 第三条，甲 |R-1|R2'


class Archive(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.root = Path(tmp.name)
        self.addCleanup(lambda: self.assertFalse(self.root.exists()))
        self.addCleanup(tmp.cleanup)
        self.snap = self.root / 'snap'
        self.snap.mkdir()
        self.src = self.root / 'input.csv'
        self.out = self.root / 'out.csv'
        self.md = self.root / 'check.md'
        self.rows = []
        self.paths = {}
        for i in range(100, 0, -1):
            q = f'W{i:03}'
            p = self.snap / (q + ['.html', '.HTM', '.Mhtml', '.PDF', '.tXt'][i % 5])
            p.write_bytes(b'\xff\x00\r\n' + q.encode())
            self.paths[q] = p
            r = {key: f'  合成,"{key}"\r\n{q} ' for key in HEADER}
            r.update(id=q, b_review=hashlib.sha256(p.read_bytes()).hexdigest() + TAIL)
            self.rows.append(r)
        self.save()

    def save(self, encoding='utf8'):
        with self.src.open('w', encoding=encoding, newline='') as f:
            w = csv.DictWriter(f, fieldnames=HEADER)
            w.writeheader()
            w.writerows(self.rows)

    def call(self, cmd, *args, expected=0):
        actual = tool.main([cmd, '--snap-dir', str(self.snap), *map(str, args)])
        self.assertEqual(actual, expected)
        self.assertEqual(EVENTS, [])

    def check(self, reason='', src=None):
        self.call('verify', '--questions', src or self.src, '--out-md', self.md, expected=int(bool(reason)))
        body = self.md.read_text('utf8')
        self.assertIn(reason or '通过 100/100', body)
        self.assertEqual(body.count('|W'), 100)

    def test_pipeline(self):
        index = self.root / 'index.csv'
        js = self.root / 'index.json'
        self.call('index', '--out-csv', index, '--out-json', js)
        data = json.loads(js.read_bytes())
        self.assertEqual(data['summary']['archived'], 100)
        self.assertTrue(index.read_bytes().startswith(b'\xef\xbb\xbf'))
        with index.open(encoding='utf-8-sig') as f:
            items = list(csv.DictReader(f))
        self.assertEqual([r['id'] for r in items], list(tool.IDS))
        for r, source in zip(items, reversed(self.rows)):
            self.assertEqual(r['sha256'], source['b_review'][:64])
            self.assertEqual(int(r['bytes']), 8)
            source['b_review'] = TAIL
        self.save('utf-8-sig')
        self.call('fill-review', '--questions', self.src, '--out', self.out)
        self.assertTrue(self.out.read_bytes().startswith(b'\xef\xbb\xbf'))
        with self.out.open(encoding='utf-8-sig', newline='') as f:
            filled = list(csv.DictReader(f))
        self.assertEqual([dict(r, b_review=r['b_review'][64:]) for r in filled], self.rows)
        self.check(src=self.out)
        self.md = self.root / 'json.md'
        jl = self.root / 'q.jsonl'
        jl.write_text('\n'.join(map(json.dumps, filled)), 'utf8')
        self.check(src=jl)

    def test_blank(self):
        self.rows[0]['b_review'] = ''
        self.save()
        self.call('fill-review', '--questions', self.src, '--out', self.out)
        with self.out.open(encoding='utf-8-sig', newline='') as f:
            self.assertEqual(next(csv.DictReader(f))['b_review'],
                             hashlib.sha256(self.paths['W100'].read_bytes()).hexdigest() + '||||')

    def test_missing(self):
        self.paths['W001'].unlink()
        self.check('缺少快照')

    def test_conflict(self):
        (self.snap / 'W005.pdf').write_bytes(b'x')
        self.check('多版本冲突')
        self.call('index', '--out-csv', self.out, expected=2)
        self.call('fill-review', '--questions', self.src, '--out', self.out, expected=2)
        self.assertFalse(self.out.exists())

    def test_empty(self):
        self.paths['W100'].write_bytes(b'')
        self.check('空快照')

    def test_duplicate(self):
        self.paths['W100'].write_bytes(self.paths['W099'].read_bytes())
        self.rows[0]['b_review'] = self.rows[1]['b_review']
        self.save()
        self.check('跨题重复快照')
        self.assertIn('通过 98/100', self.md.read_text('utf8'))

    def test_digest(self):
        old = self.rows[0]['b_review']
        self.rows[0]['b_review'] = ('1' if old[0] == '0' else '0') + old[1:]
        self.save()
        self.check('摘要不一致')

    def test_signatures(self):
        self.rows[0]['b_review'] = self.rows[0]['b_review'].replace('R2', 'ｒ１')
        self.save()
        self.check('审员为空或重名')

    def test_date(self):
        self.rows[0]['b_review'] = self.rows[0]['b_review'].replace('2024-02-29', '2026-02-30')
        self.save()
        self.check('非法日期')

    def test_format(self):
        self.rows[0]['b_review'] = 'A' * 64 + '|20260101| |1|2'
        self.rows[1]['b_review'] += '|'
        self.save()
        self.check('条款为空')
        for s in ('复核须为五段', '非法日期', '摘要格式错误'):
            self.assertIn(s, self.md.read_text('utf8'))

    def test_ids(self):
        self.rows[0]['id'] = 'W099'
        self.save()
        self.check('重复题号')
        self.assertIn('缺题', self.md.read_text('utf8'))

    def test_link(self):
        p = self.paths['W100']
        try:
            link = self.snap / 'W100.pdf'
            link.symlink_to(p)
        except OSError:
            # Windows 无创建链接权限时模拟 lstat 返回的重解析点。
            original = Path.lstat
            from types import SimpleNamespace

            def fake(path):
                info = original(path)
                if path == p:
                    return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=1024)
                return info
            print('link: simulated reparse point')
            with patch.object(Path, 'lstat', fake):
                self.check('拒绝链接')
        else:
            print('link: real')
            self.check('拒绝链接')

    def test_no_overwrite(self):
        old = self.src.read_bytes()
        self.call('index', '--out-csv', self.src, expected=2)
        self.call('index', '--out-csv', self.out, '--out-json', self.src, expected=2)
        self.assertFalse(self.out.exists())
        self.call('fill-review', '--questions', self.src, '--out', self.src, expected=2)
        self.call('verify', '--questions', self.src, '--out-md', self.src, expected=2)
        self.assertEqual(old, self.src.read_bytes())

    @classmethod
    def tearDownClass(cls):
        print('socket.events:', len(EVENTS), 'API=0 CNY=0.00')
        if EVENTS:
            raise AssertionError(EVENTS)


if __name__ == '__main__':
    unittest.main(verbosity=2)

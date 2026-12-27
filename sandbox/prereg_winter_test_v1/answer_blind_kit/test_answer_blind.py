"""Run with python -B -X utf8 test_answer_blind.py."""
import sys
sys.dont_write_bytecode = True
events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import csv
import json
import shutil
import tempfile
import unittest
import runpy
from pathlib import Path
from unittest.mock import patch
import answer_blind_tool as t
import winter_cli
from test_p1 import bank


def rows(p):
    with p.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def inventory(d):
    return {p.relative_to(d).as_posix(): t.digest(p.read_bytes())
            for p in d.rglob('*') if p.is_file()}


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=t.ROOT)
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.src, cls.nodes = cls.root/'bank.jsonl', cls.root/'nodes.json'
        cls.src.write_text(''.join(json.dumps(q)+'\n' for q in bank()), 'utf8')
        assert winter_cli.main(['run', str(cls.src), '--dry-run', '--records-out', str(cls.nodes)]) == 0
        cls.records = t.load(cls.nodes)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=self.root)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.d = self.base/'run'
        self.a, self.b = self.d/t.A, self.d/t.B
        self.start = ['prepare', str(self.src), str(self.nodes)]
        self.enterContext(patch.object(t, 'ROOT', self.base))

    def prep(self, n=16, *args):
        self.assertEqual(t.main(self.start + (['--sample-n', str(n)] if n else []) + list(args)), 0)

    def fill(self, count=0):
        for path in (self.a, self.b):
            data = rows(path)
            for r in data:
                r['label'] = 'right' if int(r['blind_id'][1:], 16) % 2 else 'wrong'
            if path == self.b:
                for r in data[:count]:
                    r['label'] = 'other'
            path.write_bytes(t.sheet(t.SHEET, data))

    def test_01_offline(self):
        self.assertFalse(events)

    def test_02_gate(self):
        for x in ('DeepSeek-flash','组别H','variant','W2_C','Ｋ０','normal','model=1',
                  '建议判级','置信度','right','@SUM','GPT','a'*64):
            with self.assertRaises(ValueError):
                t.check_text([x], [])
        t.check_text(['材料冲突，无法确定。'], [])

    def test_03_sample(self):
        self.prep(96)
        first = inventory(self.d)
        self.prep(96, '--force')
        self.assertEqual(first, inventory(self.d))
        selected = {x['key'] for x in t.load(self.d/t.MAP)['entries'].values()}
        self.assertEqual(len({(r['model'], r['group'], r['variant'], r['stage'])
                              for r in self.records if r['key'] in selected}), 96)
        for p in (self.a, self.b):
            self.assertTrue(p.read_bytes().startswith(b'\xef\xbb\xbf'))
            for row in rows(p):
                self.assertEqual(list(row), t.SHEET)
                self.assertFalse(row['label'] or row['evidence'])
                self.assertFalse(t.BAD.search(' '.join(row.values())))
        self.fill()
        self.assertEqual(t.main(['review']), 0)
        self.assertEqual(t.main(['compile']), 2)

    def test_04_filter(self):
        r = next(r for r in self.records if r['stage']=='W2')
        file = self.base/'filtered.json'
        file.write_bytes(t.encode([dict(x, label='empty_filter') if x is r else x for x in self.records]))
        self.start[2] = str(file)
        self.prep(None)
        entries = t.load(self.d/t.MAP)['entries']
        self.assertEqual(len(entries), 9599)
        self.assertNotIn(r['key'], {v['key'] for v in entries.values()})

    def test_05_enum(self):
        self.prep()
        data = rows(self.a)
        for i, r in enumerate(data):
            r['label'] = t.LABELS[i % 6]
        for p in (self.a, self.b):
            p.write_bytes(t.sheet(t.SHEET, data))
        for bad in ('', 'RIGHT', 'empty_filter', ' right'):
            data[0]['label'] = bad
            self.a.write_bytes(t.sheet(t.SHEET, data))
            self.assertEqual(t.main(['review']), 2)
        self.a.write_bytes(self.b.read_bytes())
        self.assertEqual(t.main(['review','--reject-copy']), 2)
        self.assertEqual(t.main(['review']), 0)

    def test_06_ids(self):
        self.prep()
        self.fill()
        data = rows(self.a)
        for invalid in (data[:-1], data+[data[0]], [dict(data[0], blind_id='X')]+data[1:]):
            self.a.write_bytes(t.sheet(t.SHEET, invalid))
            self.assertEqual(t.main(['review']), 2)

    def test_07_content(self):
        self.prep()
        self.fill()
        data = rows(self.a)
        data[0]['answer'] += '修改'
        self.a.write_bytes(t.sheet(t.SHEET, data))
        self.assertEqual(t.main(['review']), 2)

    def test_08_pass(self):
        self.prep(100)
        self.fill(2)
        self.assertEqual(t.main(['review']), 0)
        lock = t.load(self.d/t.LOCK)
        self.assertEqual((lock['status'], lock['agreement']), ('PASS', .98))
        self.assertEqual(len(rows(self.d/t.ARB)), 2)
        self.assertEqual(t.main(['review','--force','--threshold','1']), 2)

    def test_09_pause(self):
        self.prep()
        self.fill(16)
        self.assertEqual(t.main(['review']), 2)
        self.assertEqual(t.load(self.d/t.LOCK)['status'], 'PAUSE')
        self.assertEqual(t.main(['compile']), 2)

    def test_10_overwrite(self):
        self.prep()
        self.assertEqual(t.main(self.start), 2)
        self.prep(32, '--force')
        self.fill()
        self.assertEqual(t.main(['review']), 0)
        self.assertEqual(t.main(['review']), 2)
        self.assertEqual(t.main(['review','--force']), 0)

    def test_11_lock(self):
        self.prep()
        self.fill()
        self.assertEqual(t.main(['review']), 0)
        (self.d/t.LOCK).write_bytes(b'{}')
        self.assertEqual(t.main(['compile']), 2)

    def test_12_score(self):
        self.prep(None)
        self.fill(3)
        self.assertEqual(t.main(['review']), 0)
        arb = self.d/t.ARB
        data = rows(arb)
        self.assertEqual(len(data), 3)
        for bad in ('', 'bad'):
            arb.write_bytes(t.sheet(t.PANEL, [dict(r, final_label=bad) for r in data]))
            self.assertEqual(t.main(['compile']), 2)
        arb.write_bytes(t.sheet(t.PANEL, [dict(r, final_label='conflict') for r in data]))
        self.assertEqual(t.main(['compile']), 0)
        self.assertEqual(t.main(['compile']), 2)
        self.assertEqual(t.main(['compile','--force']), 0)
        labels = self.d/t.OUT
        self.assertEqual(list(t.load(labels).values()).count('conflict'), 3)
        out = self.base/'score'
        self.assertEqual(winter_cli.main(['score', *map(str,(self.src, self.nodes, labels, out))]), 0)
        self.assertTrue(t.load(out/'stats.json')['complete'])
        print('score complete=True', len(t.load(labels)), 'labels')

    def test_13_paths(self):
        for x in ('../x','..','a/b','C:/tmp','NUL'):
            self.assertEqual(t.main(['review','--run',x]), 2)
        try:
            self.d.symlink_to(self.root, target_is_directory=True)
        except OSError as exc:
            print('simulated link:', exc)
            with patch.object(Path,'is_symlink',return_value=True), self.assertRaises(ValueError):
                t.folder('run')
        else:
            print('real symlink rejected')
            with self.assertRaises(ValueError):
                t.folder('run')
            self.d.unlink()

    def test_14_rollback(self):
        for name in ('answer_blind_tool.py','rollback.py'):
            shutil.copyfile(Path(__file__).with_name(name), self.base/name)
        self.d.mkdir()
        (self.d/'evidence.log').write_bytes(b'keep')
        (self.d/'nested').mkdir()
        (self.d/'nested'/t.OUT).write_bytes(b'keep')
        before = inventory(self.base)
        self.prep()
        after = inventory(self.base)
        rollback = runpy.run_path(str(self.base/'rollback.py'))['main']
        self.assertEqual(rollback(['--dry-run']), 0)
        self.assertEqual(after, inventory(self.base))
        self.assertEqual(rollback([]), 0)
        restored = inventory(self.base)
        print('rollback original:', before, 'restored:', restored)
        self.assertEqual(before, restored)

    def test_15_preserve(self):
        import rollback
        self.prep()
        self.fill()
        old = inventory(self.d)
        self.assertEqual(rollback.main([]), 0)
        self.assertEqual(inventory(self.d)[t.A], old[t.A])
        self.assertEqual(inventory(self.d)[t.B], old[t.B])


if __name__ == '__main__':
    result = unittest.main(verbosity=2, exit=False).result
    print('socket.events:',len(events),'API=0 CNY=0.00 skipped=',len(result.skipped))
    sys.exit(int(bool(events or result.skipped) or not result.wasSuccessful()))

"""只读取指定证据，重算关键结果，不信任单一 PASS 标记。"""
from safety import read, sha, need, integrity
from steps import load_script, FRAME
from decimal import Decimal as D
from functools import cached_property
import csv
import re
import schema
import dual_blind as db
import winter_guard as guard
from csv_to_jsonl import convert
from authoring_qa_kit import qa_check as qa
from snapshot_archive_kit import snapshot_tool as snap
from answer_blind_kit import answer_blind_tool as ans
from release_package_kit.release_audit import scan
from budget_sim_kit import budget_sim_cli as sim
from types import SimpleNamespace
import json


def passes(fn):
    try:
        return bool(fn())
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError,ArithmeticError,csv.Error,StopIteration):
        return False


class Evidence:
    def __init__(self,w):
        self.w = w

    def obj(self,name):
        return read(self.w/name)

    @cached_property
    def frame(self):
        mod = load_script(FRAME)
        rows = schema.read(self.w/'frame.jsonl')
        need(rows == mod.validate(mod.records(self.w/'refs.csv')), '引用漂移')
        return rows

    def locked(self):
        mapping = db.sample(self.frame)
        need(mapping==self.obj('blind/private.json'), '换样')
        source = {r['citation_id']:r for r in self.frame}
        lock = self.obj('lock.json')
        sides = []
        for side,key in zip('AB',('first','second')):
            name = side+'.csv'
            original = db.read_sheet(self.w/'blind'/name)
            rows = db.read_sheet(self.w/name)
            idx = db.index(rows,mapping)
            need(idx==lock[key] and len(original)==270 and
                 {r['blind_id'] for r in original}==mapping.keys(), '锁定内容漂移')
            for r in original+rows:
                src = source[mapping[r['blind_id']]]
                need(tuple(r)==db.HEADER and all(r[k]==db.masked(src[k],src['domain']) for k in db.CONTEXT)
                     and not re.search(r'https?://|豆包|元宝|千问|deepseek|qwen|doubao|yuanbao|sk-[\w-]{12,}|[0-9a-f]{64}',
                                       ' '.join(v for k,v in r.items() if k!='blind_id'),re.I), '泄露')
            sides.append(idx)
        a,b = sides
        metrics = {k:db.coefficients([(a[i][k],b[i][k]) for i in mapping]) for k in db.FIELDS}
        need(all(not any(r[k] for k in (*db.FIELDS,'evidence_sentence'))
                 for name in ('A.csv','B.csv') for r in db.read_sheet(self.w/'blind'/name)), '原模板带标签')
        return (a!=b and all(v['passed'] for v in metrics.values()) and lock['result']['status']=='PASS'
                and lock['result']['fields']==metrics and lock['result']['failed']==[]
                and {p.name for p in (self.w/'blind').iterdir()}=={'private.json','A.csv','B.csv'})

    def bounds(self):
        return db.bounds(self.obj('blind/private.json'),db.read_sheet(self.w/'final.csv'))==self.obj('bounds.json')

    def merged(self):
        from steps import COL
        parts = sorted((self.w/'parts').glob('*.csv'))
        mod = load_script(COL)
        return len(parts)==5 and mod.questions(parts,True)==mod.read_csv(self.w/'merged.csv')

    @cached_property
    def bank(self):
        rows = schema.read(self.w/'bank.jsonl')
        need(rows==convert(self.w/'filled.csv'), '题本漂移')
        guard.preflight(rows)
        return rows

    def snapshots(self):
        items,summary,errors = snap.scan(self.w/'snap')
        hashes = {r['id']:r['sha256'] for r in items}
        return not summary['unsafe'] and snap.report(self.bank,hashes,summary,errors,'')[1]==0

    def quality(self):
        rows = qa.read(self.w/'filled.csv')
        result = qa.check(rows,qa.DEFAULT)
        return result['summary']['通过']==100 and result['summary']==self.obj('qa.json')['summary']

    def ready(self):
        need(self.merged(), '拆合')
        initial = convert(self.w/'merged.csv')
        for a,b in zip(initial,self.bank,strict=True):
            need(dict(a,b_review=b['b_review'])==b and a['b_review'].split('|')[1:]==b['b_review'].split('|')[1:], '合表漂移')
        return self.snapshots() and self.quality()

    def budget(self):
        report = self.obj('budget/simulate.json')
        p = report['parameters']
        row, = report['rows']
        cap,fuse = D(str(p['cap'])),D(str(p['fuse']))
        need(D('971.52')<=fuse<=cap<=1000 and p['max_tokens']==512 and p['questions']=='100'
             and p['multiplier']=='10' and p['profile']=='normal' and D(p['retry'])==D(p['empty'])==0,'预算参数')
        cfg = SimpleNamespace(cap=cap,fuse=fuse,max_tokens=512,latency=D(p['latency']),concurrency=p['concurrency'])
        expected = sim.scenario(cfg,100,'normal',D(0),10,D(0))
        return (report['command']=='simulate' and report['ok'] is True and not row['downgrade']
                and D(row['worst_cny'])==D('971.52') and row==json.loads(json.dumps(expected,default=str)))

    def clean(self):
        need(not any(p.suffix.lower() in ('.sqlite','.db','.sqlite3') or p.name.startswith('winter.sqlite')
                     for p in self.w.iterdir()), '旧账本')
        return all(not (self.w/k).exists() for k in ('nodes.json','answers','score','winter.sqlite','public','audit.json','check','diff','live'))

    @cached_property
    def targets(self):
        records = self.obj('nodes.json')
        guard.check_plan(records)
        need(all((r.get('label')=='empty_filter' and r['stage'] in ('W2','W2_C'))
                 or (isinstance(r.get('text'),str) and r['text']!='SIMULATED') for r in records), '非正式节点')
        return {r['key'] for r in records if r['stage'] in (*ans.STRATEGIES,'K0','K1','K2')
                and r.get('label')!='empty_filter'}

    def answers(self):
        folder = self.w/'answers'
        lock = read(folder/ans.LOCK)
        labels = read(folder/ans.OUT)
        entries = read(folder/ans.MAP)['entries']
        left,right = [ans.index(folder/name,entries,ans.SHEET,'label') for name in (ans.A,ans.B)]
        differences = {k:entries[k] for k in entries if left[k]['label']!=right[k]['label']}
        panel = ans.index(folder/ans.ARB,differences,ans.PANEL,'final_label')
        stats = db.coefficients([(left[k]['label'],right[k]['label']) for k in entries])
        need(stats['passed'] and stats['agreement']>=.8 and lock['threshold']>=.8 and
             all(lock[k]==stats[k] for k in ('agreement','kappa','alpha')), '回答信度不足')
        need(labels=={v['key']:panel[k]['final_label'] if k in panel else left[k]['label']
                      for k,v in entries.items()}, '回答标签漂移')
        return (lock['status']=='PASS' and lock['total']==lock['n']==len(self.targets)
                and set(labels)==self.targets=={r['key'] for r in entries.values()}
                and set(labels.values())<=set(ans.LABELS)
                and lock['inputs']=={k:sha(folder/k) for k in (ans.MAP,ans.A,ans.B)})

    def tables(self):
        return all((self.w/'public'/('tables.'+ext)).read_text('utf8').count(marker)==5
                   for ext,marker in [('md','## T'),('tex',r'\textbf{T')])

    def publishable(self):
        result = scan(self.w/'public',set(),set(),True)
        return result==self.obj('audit.json') and result['files']==2 and not (result['red'] or result['yellow'])

    def status(self):
        tasks = [
            (1,'四平台 2,160 条引用',lambda:self.frame),
            (1,'270 条双盲与原评锁',self.locked),
            (1,'裁定及 U 类上下界',self.bounds),
            (2,'五人各 20 题拆合',self.merged),
            (2,'100 题与快照双签',self.snapshots),
            (2,'去捷径与合表一致',self.ready),
            (3,'预算预演',self.budget),
            (3,'双模型正式节点 19,200 条',lambda:self.targets),
            (3,'回答双审 9,600 条（扣除空筛）',self.answers),
            (3,'计分',lambda:self.obj('score/stats.json')['complete'] is True and bool(self.obj('score/metrics.json'))),
            (4,'五表双格式',self.tables),
            (4,'稿件与表格一致',lambda:(self.w/'draft.md').stat().st_size and all(
                self.obj(k+'/'+k+'.json')['status']=='PASS' for k in ('check','diff'))),
            (4,'严格封箱安检',self.publishable)]
        rows = []
        ready = True
        for stage,title,fn in tasks:
            state = 'BLOCKED' if not ready else 'DONE' if passes(fn) else 'READY'
            rows.append(dict(stage=stage,title=title,state=state))
            ready = state=='DONE'
        return rows

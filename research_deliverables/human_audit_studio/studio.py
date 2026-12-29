"""Winter100 人工复核工作台。"""
import argparse
import csv
import difflib
import hashlib
import json
import re
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'data_sourcing'
PACK = DATA / 'human_review_and_provenance'
PROBE = DATA / 'local_collectors/domain_120_probe_results_v2.csv'
CAAC = ('W086', 'W087', 'W088')
OPTIONS = {'questions': ('pass', 'replace'), 'domains': tuple('ABCDX'),
           'changes': ('stable', 'rework')}


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def lines(path):
    for line in path.read_text('utf-8-sig').splitlines():
        if line.strip():
            yield json.loads(line)


def questions():
    md = (PACK / 'review_22_questions.md').read_text('utf-8-sig')
    ids = re.findall(r'^\|\s*(W\d{3})\s*\|', md, re.M)
    bank = {x['question_id']: x for x in table(
        ROOT / 'daily_data_collection/question_bank_100_verified.csv')}
    snaps = {x['question_id']: x for x in lines(
        DATA / 'public_web_snapshots/official_sources_100_snapshots.jsonl')}
    return [dict(bank[k], id=k, extra=k not in ids, alert=k in CAAC,
                 snap=snaps.get(k, {}))
            for k in ids + [i for i in CAAC if i not in ids]]


def domains(probe=PROBE):
    results = {x['domain'].lower(): x for x in table(probe)} if probe.exists() else {}
    return [dict(x, id=x['domain'], probe=results.get(x['domain'].lower()))
            for x in table(PACK / 'review_120_domains_pack.csv')]


def changes():
    groups = {}
    for x in lines(ROOT / 'winter100_controlled_corpus/clean_eval_v2/body_changes.jsonl'):
        key = (x['question_id'], x['before'])
        group = groups.setdefault(key, [])
        if group and any(group[0][k] != x[k] for k in ('after', 'is_true')):
            raise ValueError('同篇存在不同改写或标签：' + x['page_id'])
        group.append(x)
    out = []
    for (qid, before), group in groups.items():
        after = group[0]['after']
        diff = difflib.SequenceMatcher(None, before, after, autojunk=False)
        parts = [(op, before[a:b], after[c:d]) for op, a, b, c, d in diff.get_opcodes()]
        uid = qid + '-' + hashlib.sha256(before.encode()).hexdigest()
        out.append(dict(id=uid, qid=qid, parts=parts, truth=group[0]['is_true'],
                        pages=[x['page_id'] for x in group]))
    return out


def valid_url(s):
    if not isinstance(s, str) or re.search(r'[\s\\\x00-\x1f]', s):
        return False
    u = urlsplit(s)
    return u.scheme in ('http', 'https') and u.hostname and u.username is None and u.port != 0


class Studio:
    def __init__(self, folder=HERE / 'audit_decisions'):
        self.folder = folder
        self.rows = dict(questions=questions(), domains=domains(), changes=changes())
        self.saved = {}
        for name, rows in self.rows.items():
            if len({x['id'] for x in rows}) != len(rows):
                raise ValueError('重复标识：' + name)
            path = folder / (name + '.json')
            self.saved[name] = json.loads(path.read_text('utf8')) if path.exists() else {}

    def save(self, request):
        name, key, choice = (request[k] for k in ('module', 'id', 'choice'))
        if choice not in OPTIONS[name]:
            raise ValueError('无效决定')
        row = next((x for x in self.rows[name] if x['id'] == key), None)
        if not row:
            raise ValueError('未知记录')
        value = dict(choice=choice, time=datetime.now(timezone.utc).isoformat())
        if choice == 'replace':
            url = request.get('url')
            if not valid_url(url):
                raise ValueError('请填写完整的 HTTP(S) 地址')
            value['url'] = url
        if name == 'changes':
            value.update(question_id=row['qid'], page_ids=row['pages'])
        updated = {**self.saved[name], key: value}
        self.folder.mkdir(exist_ok=True)
        path = self.folder / (name + '.json')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding='utf8')
        tmp.replace(path)
        self.saved[name] = updated
        return value


class Handler(BaseHTTPRequestHandler):
    def send(self, data, status=200):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', ('text/html' if html else 'application/json') + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = '127.0.0.1:' + str(self.server.server_port)
        return self.headers.get('Host') == host and self.headers.get('Origin', 'http://' + host) == 'http://' + host

    def do_GET(self):
        if not self.allowed():
            return self.send({}, 403)
        if self.path == '/':
            return self.send((HERE / 'index.html').read_bytes())
        if self.path == '/data':
            s = self.server.studio
            return self.send(dict(rows=s.rows, saved=s.saved))
        self.send({}, 404)

    def do_POST(self):
        if not self.allowed() or self.path != '/save' or self.headers.get_content_type() != 'application/json':
            return self.send({}, 403)
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 8192:
                raise ValueError('请求长度异常')
            self.send(self.server.studio.save(json.loads(self.rfile.read(size))))
        except (KeyError, TypeError, ValueError) as exc:
            self.send(dict(error=str(exc)), 400)
        except OSError:
            self.send(dict(error='写入失败，请检查目录权限和磁盘空间'), 500)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8766)
    with HTTPServer(('127.0.0.1', parser.parse_args().port), Handler) as server:
        server.studio = Studio()
        print(f'http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

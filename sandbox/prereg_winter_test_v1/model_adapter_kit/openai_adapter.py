"""Winter dual adapter. Separate rehearsal ledger; formal runs use runner's ledger."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import hashlib
import http.client
import json
import os
import re
import sqlite3
import time
from decimal import Decimal as D
from urllib.error import HTTPError, URLError
from urllib.request import Request
from urllib.parse import urlsplit
from unittest.mock import patch
import runner_skeleton as runner
import winter_cli
from schema import need, unique

TEMPLATE = HERE / 'config_template.json'
FIELDS = set('name base_url model_id api_key_env input_cny_m output_cny_m timeout_sec '
             'max_retries backoff_base_sec temperature max_tokens'.split())
RETRY = {429, 500, 502, 503, 504}


class Stop(RuntimeError):
    pass


def load(path=TEMPLATE):
    data = json.loads(Path(path).read_bytes(), object_pairs_hook=unique)
    need(type(data) is dict and set(data) == {'model_0', 'model_1'}, 'two models required')
    models = [data['model_0'], data['model_1']]
    for m in models:
        need(type(m) is dict and set(m) == FIELDS and
             'sk-' not in json.dumps(m).lower(), 'forbidden configuration')
        for k in ('name', 'model_id', 'api_key_env', 'base_url'):
            need(type(m[k]) is str and m[k].strip() and m[k] == m[k].strip(), 'invalid field')
        need(re.fullmatch('[A-Z_][A-Z_0-9]*', m['api_key_env']), 'environment name')
        need(re.fullmatch(r'https://[A-Za-z0-9.-]+(?::[0-9]+)?(?:/[\w./-]*)?', m['base_url']), 'HTTPS required')
        for k in ('input_cny_m', 'output_cny_m'):
            need(type(m[k]) is str and re.fullmatch(r'\d{1,6}(?:\.\d{1,12})?', m[k])
                 and D(m[k]) > 0, 'invalid price')
        for k in ('timeout_sec', 'backoff_base_sec'):
            need(type(m[k]) in (float, int) and 0 < m[k] <= 3600, 'invalid timing')
        need(type(m['max_retries']) is int and 0 <= m['max_retries'] <= 10, 'retry count')
        need(type(m['max_tokens']) is int and m['max_tokens'] > 0 and
             type(m['temperature']) in (int, float) and m['temperature'] == 0, 'generation parameters')
    for field in ('model_id', 'api_key_env'):
        need(models[0][field] != models[1][field], 'models must differ')
    need(models[0]['model_id'] == 'deepseek-flash', 'primary model')
    return models


def secret(m):
    value = os.getenv(m['api_key_env'], '').strip()
    need(value and value.isascii() and value.isprintable(), 'missing or invalid credential')
    return value


def redact(text, models):
    for m in models:
        token = os.getenv(m['api_key_env'], '').strip()
        if token:
            text = text.replace(token, '[hidden]')
    return re.sub(r'(?i)authorization[^\r\n]*|sk-[\w.-]+|bearer\s+\S+', '[hidden]', text)


def https(req, timeout):
    u = urlsplit(req.full_url)
    conn = http.client.HTTPSConnection(u.hostname, u.port, timeout=timeout)
    try:
        conn.request('POST', u.path, req.data, dict(req.header_items()))
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def unpack(raw, models):
    text = raw.decode('utf8', 'replace') if isinstance(raw, bytes) else raw
    if not isinstance(text, str):
        return None, 'invalid', ''
    sample = redact(text, models)[:180]
    obj = None
    try:
        obj = json.loads(text, object_pairs_hook=unique)
        choice = obj['choices'][0]
        body = choice['message']['content']
        if not isinstance(body, str):
            return obj, 'invalid', sample
        body = redact(body, models)
        sample = body[:180]
        clean = body.strip()
        status = 'ok'
        if choice.get('finish_reason') == 'length' or (clean.startswith('```') and clean.count('```') < 2):
            status = 'truncated'
        elif clean.startswith('```') and clean.endswith('```'):
            clean = re.sub(r'^```(?:[\w+-]*\r?\n)?', '', clean[:-3]).strip()
            status = 'fenced'
        if not clean:
            status = 'empty'
        elif '\ufffd' in clean or any(0xd800 <= ord(c) <= 0xdfff for c in clean):
            status = 'encoding'
        return obj, status, sample, clean
    except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
        return obj, 'empty' if not text.strip() else 'invalid', sample


def charge(obj, m):
    try:
        u = obj['usage']
        a, b = u['prompt_tokens'], u['completion_tokens']
        total = u.get('total_tokens', a+b)
        if type(a) is type(b) is type(total) is int and 0 < a <= 10**9 and 0 <= b <= 10**9 and total == a+b:
            return (a*D(m['input_cny_m']) + b*D(m['output_cny_m'])) / 1000000
    except (TypeError, KeyError, AttributeError):
        pass
    return None


def send(models, i, prompt, stage, transport, before, sleeper, retries):
    m = models[i]
    payload = dict(model=m['model_id'], temperature=m['temperature'],
                   max_tokens=64 if stage.startswith('grade') else m['max_tokens'],
                   messages=[dict(role='user', content=prompt)])
    if not i:
        payload['thinking'] = {'type': 'disabled'}
    for n in range(retries+1):
        req = Request(m['base_url'].rstrip('/')+'/chat/completions', json.dumps(payload).encode(),
                      {'Content-Type': 'application/json', 'Authorization': 'Bearer '+secret(m)})
        before(n)
        try:
            code, raw = transport(req, m['timeout_sec'])
        except HTTPError as exc:
            code, raw = exc.code, b""
        except (TimeoutError, ConnectionError, http.client.IncompleteRead, URLError):
            code, raw = 503, b''
        except Exception:
            raise Stop('transport failed') from None
        if type(code) is not int or not 100 <= code <= 599:
            raise Stop('invalid HTTP status')
        if code == 200:
            obj, status, sample, *answer = unpack(raw, models)
            cost = charge(obj, m)
            return dict(status=status, sample=sample, text=answer[0] if answer else '',
                        retries=n, cost=str(cost) if cost is not None else None,
                        usage={k: obj['usage'][k] for k in ('prompt_tokens','completion_tokens')}
                        if cost is not None else {})
        if code not in RETRY or n == retries:
            raise Stop(f'HTTP {code}; retries={n}')
        sleeper(m['backoff_base_sec'] * 2**n)


class Adapter:
    """One writer. An unacknowledged attempt remains reserved until reconciliation."""
    def __init__(self, path, config=TEMPLATE, *, transport=None, sleeper=time.sleep,
                 fuse='1000', cap='1000', multiplier=10):
        self.models = load(config)
        need(callable(transport), 'explicit transport required')
        self.transport, self.sleep = transport, sleeper
        limits = [D(str(x)) for x in (fuse, cap)]
        need(all(x.is_finite() and x > 0 for x in limits), 'limits')
        self.limit = min(limits)
        need(self.limit.is_finite() and self.limit > 0 and type(multiplier) is int
             and 1 <= multiplier <= 100, 'limits')
        self.units = [D('.0092'), D('.0092')*multiplier]
        for m, unit in zip(self.models, self.units):
            check_price(m, unit)
        need(Path(path).resolve() != HERE.parent/'winter.sqlite', 'reserved runner database')
        self.db = db = sqlite3.connect(path, timeout=0)
        try:
            db.execute('pragma locking_mode=exclusive')
            db.execute('begin exclusive')
            tables = {r[0] for r in db.execute("select name from sqlite_master where type='table'")}
            need(not tables or tables == {'ledger','jobs','audit'}, 'foreign database')
            db.execute('create table if not exists ledger(id integer primary key, fp, spent, held, halted)')
            db.execute('create table if not exists jobs(k text primary key, response text, cost text)')
            db.execute('create table if not exists audit(k text primary key, fingerprint, state, retries, sample)')
            fp = digest([self.models, str(fuse), str(cap), multiplier])
            db.execute("insert or ignore into ledger values(1,?,'0','0',0)", (fp,))
            need(db.execute('select fp from ledger').fetchone()[0] == fp, 'ledger changed')
            db.commit()
        except BaseException:
            db.close()
            raise

    def close(self):
        self.db.close()

    def balance(self):
        a, b, stop = self.db.execute('select spent,held,halted from ledger').fetchone()
        return D(a), D(b), bool(stop)

    def ask(self, key, model, prompt, stage='P'):
        need(type(key) is str and key.strip() and type(model) is int and model in (0,1), 'node')
        need(redact(key, self.models) == key, 'unsafe key')
        db = self.db
        fp = digest([model, prompt, stage])
        old = db.execute('select fingerprint,response from audit join jobs using(k) where k=?', (key,)).fetchone()
        if old:
            need(old[0] == fp, 'key conflict')
            if old[1] is not None:
                return json.loads(old[1])
        if db.execute('select 1 from jobs where response is null').fetchone():
            raise Stop('pending reconciliation')
        unit = self.units[model]

        def reserve(n):
            spent, held, halted = self.balance()
            if halted or spent + held + unit >= self.limit:
                with db:
                    db.execute('update ledger set halted=1')
                    db.execute("insert or replace into audit values(?,?,'fused',?,'')", (key, fp, n))
                raise Stop('fused')
            with db:
                db.execute('insert or ignore into jobs(k) values(?)', (key,))
                db.execute("insert or replace into audit values(?,?,'pending',?,'')", (key, fp, n))
                db.execute('update ledger set held=?', (str(held+unit),))

        try:
            result = send(self.models, model, prompt, stage, self.transport, reserve,
                          self.sleep, self.models[model]['max_retries'])
        except Stop as e:
            with db:
                db.execute("update audit set state=? where k=? and state='pending'", (str(e), key))
            raise
        result['pending'] = result['cost'] is None
        spent, held, _ = self.balance()
        cost = D(result['cost']) if result['cost'] is not None else None
        over = cost is not None and cost > unit
        with db:
            db.execute('update audit set state=?, sample=? where k=?',
                       ('overrun' if over else result['status'], json.dumps(result['sample']), key))
            if cost is not None:
                db.execute('update ledger set spent=?, held=?, halted=?',
                           (str(spent+cost), str(held-unit), int(over)))
                db.execute('update jobs set response=?, cost=? where k=?',
                           (None if over else json.dumps(result), str(cost), key))
        if over:
            raise Stop('overrun; reconcile')
        return result


def check_price(m, unit):
    need(3000*D(m['input_cny_m']) + max(64,m['max_tokens'])*D(m['output_cny_m'])
         <= unit*1000000, 'price exceeds reserve')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def bridge(argv, config=TEMPLATE, *, transport=None):
    """Single-thread CLI wrapper. No transport means no live permission."""
    models = load(config)
    flags = list(argv)
    if '--live' not in flags:
        if '--dry-run' not in flags:
            flags.append('--dry-run')
        return winter_cli.main(['run', *flags])
    need(callable(transport), 'live transport not authorized')
    parser = runner.parser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--records-out', required=True)
    args = parser.parse_args(flags)
    need(not args.allow_mock and all(m['max_tokens'] == args.max_tokens for m in models), 'formal parameters')

    def cfg(prefix):
        m = models[('MAIN', 'EXT').index(prefix)]
        return m['base_url'], secret(m), m['model_id'], m['input_cny_m'], m['output_cny_m']

    def request(cfg, prompt, primary, stage, max_tokens):
        result = send(models, int(not primary), prompt, stage, transport, lambda n: None, None, 0)
        if result['cost'] is None or result['status'] != 'ok':
            raise Stop('abnormal response; reconcile')
        u = result['usage']
        u['total_tokens'] = sum(u.values())
        return dict(choices=[dict(message=dict(content=result['text']))], usage=u), D(result['cost'])

    with patch.object(runner, 'config', cfg), patch.object(runner, 'request', request):
        return winter_cli.main(['run', *flags])


if __name__ == '__main__':
    bridge(sys.argv[1:])

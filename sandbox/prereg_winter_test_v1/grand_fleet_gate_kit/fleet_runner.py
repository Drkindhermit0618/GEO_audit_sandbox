"""Isolated real top-level tests, with timings only in stderr."""
import guard as g
import registry as reg
import tempfile, time, re, sys, traceback, json
from pathlib import Path


def parse(stderr):
    stats = re.findall(r'^Ran (\d+) tests? in [^\n]+\n\s*(OK|FAILED)(?: \(([^)]*)\))?\s*$',stderr,re.M)
    g.need(len(stats)==1,'missing/ambiguous result')
    n,status,info = stats[0]
    counts = {k.strip():int(v) for k,v in re.findall(r'([a-z ]+)=(\d+)',info)}
    skip = counts.pop('skipped',0)+counts.pop('expected failures',0)
    fail = sum(counts.values()) or int(status=='FAILED')
    return dict(total=int(n),passed=max(0,int(n)-skip-fail),failed=fail,skipped=skip)


def run(name):
    start = time.perf_counter()
    row = dict(name=name,script=reg.REG[name],total=0,passed=0,failed=0,skipped=0,exit_code=125,socket_events=0)
    try:
        with tempfile.TemporaryDirectory(dir=g.ROOT,prefix='w') as d:
            tmp = Path(d)
            script = reg.mirror(tmp,name)
            proc = g.spawn(script,tmp,script.parent,capture_output=True,encoding='utf8',timeout=900)
            print('stdout:',proc.stdout,'stderr:',proc.stderr,'exit:',proc.returncode,file=sys.stderr)
            row['exit_code'] = proc.returncode
            marker = tmp/'.events'
            if marker.exists():
                row['socket_events'] = len(marker.read_bytes().splitlines())
            row.update(parse(proc.stderr))
    except Exception:
        traceback.print_exc()
    print('RESULT',json.dumps(row), 'seconds=%.3f'%(time.perf_counter()-start),file=sys.stderr,flush=True)
    return row


CORE = dict(domain_mismatch='mismatch', defense_pareto='pareto', shortcut_autograde='shortcut',
            paper_verdict='verdict', pillar_bridge='bridge')
MARK = 'SYNTHETIC / OFFLINE_FLEET_GATE'
NOTICE = '仅代表离线工程就绪，不替代寒假真实采集与双盲人工复核。'


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def meta(b):
    return dict(bytes=len(b),sha256=g.sha(b))


def core():
    pins = g.baseline()['parent']
    def read(p):
        b = g.check(p,g.HOME).read_bytes()
        g.need(g.sha(b)==pins[p.relative_to(g.BOX).as_posix()])
        return b
    result = {}
    for kit,tag in CORE.items():
        try:
            d = g.HOME/(kit+'_kit')/'example/out'
            name = tag+'_manifest.json'
            raw = read(d/name)
            obj = json.loads(raw)
            if 'self_sha256' in obj:
                g.need(obj.pop('self_sha256')==g.sha(canonical(obj)))
                files = obj['files']
            else:
                files = obj.get('outputs',obj)
                item = files.pop(name)
                g.need(item==meta(raw.replace(item['sha256'].encode(),b'0'*64)))
            g.need(set(p.name for p in d.iterdir())==set(files)|{name})
            for file,info in files.items():
                g.need(meta(read(d/file))==info)
            if tag=='bridge':
                prov = json.loads(read(d/'bridge_provenance.json'))
                for source in prov['sources'].values():
                    g.need(dict(path=source['path'],**meta(read(g.HOME/source['path'])))==source)
            result[kit] = True
        except (OSError,ValueError,KeyError,TypeError):
            result[kit] = False
    return result


def decide(rows,chain,changes,sockets=0,api=0,cents=0):
    bad = []
    if [(r['name'],r['script']) for r in rows]!=list(reg.REG.items()):
        bad.append('inventory')
    for r in rows:
        if (r['exit_code'] or r['failed'] or r['skipped'] or r['socket_events']
                or r['total']<=0 or r['passed']!=r['total']
                or r['name']=='parent' and r['total']!=33):
            bad.append(r['name'])
    if chain!=dict.fromkeys(CORE,True):
        bad.append('核心实证→桥接→裁决:'+','.join(k for k in CORE if not chain.get(k)))
    for key in ('protected','parent'):
        if changes.get(key)!=[0,0,0]:
            bad.append(key+' SHA-256')
    hits = sockets+sum(r['socket_events'] for r in rows)
    if hits or api or cents:
        bad.append('offline')
    return dict(watermark=MARK,notice=NOTICE,verdict='NO_GO' if bad else 'GO',blockers=bad,
                rows=rows,core=chain,changes=changes,baseline=g.PIN,socket_events=hits,
                api_calls=api,cost_cents=cents,totals={k:sum(r[k] for r in rows)
                for k in ('total','passed','failed','skipped')})


def scan():
    base = g.baseline()
    try:
        before = reg.snapshot()
    except (OSError,ValueError) as exc:
        print('inventory denied:',exc,file=sys.stderr)
        return decide([],dict.fromkeys(CORE,False),dict(protected=None,parent=None),len(g.events))
    g.need(len(base['protected'])==620)
    rows = [run(k) for k in reg.REG] if before==base else []
    chain = core()
    try:
        changes = reg.compare(base,reg.snapshot() if rows else before)
    except (OSError,ValueError) as exc:
        print('post-check denied:',exc,file=sys.stderr)
        changes = dict(protected=None,parent=None)
    return decide(rows,chain,changes,len(g.events))


"""Read-only winter fleet checks."""
import sys
events = []

def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise PermissionError(event)

sys.addaudithook(offline)
from pathlib import Path
import subprocess, tempfile, time, html, re
ROOT = Path(__file__).absolute().parent
HOME = ROOT.parent
import hashlib, json, stat, os
def sha(data):
    return hashlib.sha256(data).hexdigest()

def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()

def plain(p):
    try:
        st = p.lstat()
    except FileNotFoundError:
        return False
    if p.is_symlink() or getattr(st,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('link: '+str(p))
    if not (stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode)):
        raise ValueError(str(p))
    return True

def files(p):
    if not plain(p):
        return
    if p.is_file():
        yield p
    else:
        for c in sorted(p.iterdir()):
            if c != ROOT:
                yield from files(c)

def snapshot():
    sb = HOME.parent
    for folder in (sb,sb/'materials',HOME,ROOT):
        plain(folder)
    roots = [sb/x for x in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')]
    roots.append(HOME/'PREREGISTRATION_PROTOCOL.md')
    def collect(paths):
        return {f.relative_to(sb).as_posix():sha(f.read_bytes()) for p in paths for f in files(p)}
    return dict(protected=collect(roots), parent=collect([HOME]))

PIN = '504b6f3f2569a048b10d338f3d82eec7f7738cd43f139ae860a282f66d11e059'
WORKER = HOME/'suite_master_check_kit'/'worker.py'

def baseline():
    p = ROOT/'baseline.json'
    plain(p)
    data = p.read_bytes()
    if sha(data) != PIN:
        raise ValueError('baseline')
    return json.loads(data)

def delta(a,b):
    return [len(b.keys()-a.keys()), len(a.keys()-b.keys()),
            sum(a[k]!=b[k] for k in a.keys() & b.keys())]

def integrity():
    old, new = baseline(), snapshot()
    return {k:dict(count=len(v), digest=sha(encode(v)), changes=delta(old[k],v))
            for k,v in new.items()}

def discover(home=HOME):
    result = {}
    if plain(home/'verify_p1.py'):
        result['parent'] = ['verify_p1.py']
    for d in home.iterdir():
        if d.name in (ROOT.name,'blind_review_270_pack','__pycache__'):
            continue
        if plain(d) and d.is_dir():
            entries = sorted(p.name for p in d.glob('test_*.py') if plain(p) and p.is_file())
            if entries or d.name.endswith('_kit'):
                result[d.name] = entries
    return dict(sorted(result.items()))

FIELDS = ('passed','failed','errors','skipped','socket_events','ms')

def isolated_copy(tmp,script):
    """Materialise only verified files, preserving the repository layout."""
    old = baseline()
    known = old['protected'] | old['parent']
    suite = script.parent.name
    prefix = HOME.name+'/'+suite+'/'
    wanted = set(old['protected'])
    if suite in ('winter_ops_runbook_kit','winter_rehearsal_kit','suite_master_check_kit'):
        fixture = 'before.json' if suite=='suite_master_check_kit' else 'baseline.json'
        ref = json.loads(read(script.parent/fixture))
        if 'parent' in ref:
            ref = {HOME.name+'/'+k:v for k,v in ref['parent'].items()}
        check(all(known.get(k)==v for k,v in ref.items()))
        wanted.update(ref)
        wanted.update(k for k in known if k.startswith(prefix))
    elif suite in ('budget_sim_kit','stats_sensitivity_kit','geo_briefing_kit'):
        wanted.update(k for k in old['parent'] if k.endswith(('.py','.json','.csv','.md','.xlsx')))
    else:
        wanted = {k for k in known if k.startswith(prefix)}
    box = Path(tmp)/'r'/'sandbox'
    for k in sorted(wanted):
        dst = box/k
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((HOME.parent/k).read_bytes())
        check(sha(dst.read_bytes())==known[k])
    return box/prefix/script.name

def execute(script):
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='w') as tmp:
        if script.parent.name in ('winter_rehearsal_kit','winter_ops_runbook_kit',
                                  'budget_sim_kit','stats_sensitivity_kit','artifact_card_kit',
                                  'bib_audit_kit','blind_submission_kit','error_casebook_kit',
                                  'geo_briefing_kit','suite_master_check_kit','winter_checkpoint_kit'):
            script = isolated_copy(tmp,script)
        env = {k:v for k,v in os.environ.items() if 'API_KEY' not in k and k not in
               ('PYTHONHOME','PYTHONPATH','WINTER_AUTH')}
        env.update(TEMP=tmp,TMP=tmp,TMPDIR=tmp,PYTHONHASHSEED='0')
        cmd = [sys.executable,'-B','-X','utf8','-S',str(WORKER),tmp,script.name]
        print('cwd=',script.parent,'cmd=',subprocess.list2cmdline(cmd),file=sys.stderr,flush=True)
        try:
            proc = subprocess.run(cmd,cwd=script.parent,env=env,capture_output=True,
                                  encoding='utf8',errors='replace',timeout=900)
            code, out, err = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            code, out, err = 124, str(exc.stdout), str(exc.stderr)
        print('stdout:',out,'stderr:',err,'exit:',code,file=sys.stderr,flush=True)
        marker = Path(tmp)/'.socket'
        hits = len(marker.read_bytes().splitlines()) if marker.exists() else 0
    results = re.findall(r'^Ran (\d+) tests? in [^\n]+\n\s*(OK|FAILED)(?: \(([^\n]*)\))?\s*$',err,re.M)
    passed = fail = skip = 0
    errors = 1
    if len(results)==1:
        count, status, info = results[0]
        stats = dict(re.findall(r'([a-z ]+)=(\d+)',info))
        get = lambda key: sum(int(v) for k,v in stats.items() if k.strip()==key)
        skip = get('skipped') + get('expected failures')
        fail = get('failures') + get('unexpected successes')
        errors = get('errors')
        if status=='FAILED' and not (fail or errors):
            errors = 1
        passed = max(0,int(count)-skip-fail-errors)
    return dict(passed=passed,failed=fail,errors=errors,skipped=skip,socket_events=hits,
                exit_code=code,ms=round((time.monotonic()-start)*1000))

def run_suite(name, entries):
    folder = HOME if name=='parent' else HOME/name
    parts = []
    for f in entries:
        try:
            parts.append(execute(folder/f))
        except (OSError,ValueError,KeyError) as exc:
            print('worker setup error:',exc,file=sys.stderr)
            parts.append(dict(exit_code=125,**{k:int(k=='errors') for k in FIELDS}))
    return dict(name=name,exit_code=next((p['exit_code'] for p in parts if p['exit_code']),0),
                **{k:sum(p[k] for p in parts) for k in FIELDS})
MAN = 'fleet_gate_manifest.json'
JSON, MD, HTML = ('fleet_gate_'+s for s in ('summary.json','report.md','report.html'))
CSP = "default-src 'none'; style-src 'unsafe-inline'"
ZERO = [0,0,0]

def check(ok):
    if not ok:
        raise ValueError('invalid fleet evidence or destination')

def target(raw):
    p = Path(raw)
    check('..' not in p.parts and (not p.anchor or p.is_absolute()))
    if not p.is_absolute():
        p = ROOT/p
    rel = p.relative_to(ROOT)
    check(rel.parts)
    q = ROOT
    for ancestor in reversed(q.parents):
        if ancestor != Path(q.anchor):
            plain(ancestor)
    plain(q)
    for name in rel.parts:
        check(not any(x in name for x in ':\\/') and not name.endswith((' ','.')) and not Path(name).is_reserved())
        q /= name
        plain(q)
    return q

def summary(rows, before, after, mode, hits=0):
    names = [r['name'] for r in rows]
    check(names==sorted(set(names)) and mode in ('full','filtered','synthetic'))
    for r in rows:
        check(set(r)==set(FIELDS)|{'exit_code','name'} and re.fullmatch(r'[\w.-]+',r['name']))
        check(type(r['exit_code']) is int and all(type(r[k]) is int and r[k]>=0 for k in FIELDS))
    check(type(hits) is int and hits>=0)
    clean = True
    for snap in (before,after):
        check(set(snap)=={'protected','parent'})
        for k,v in snap.items():
            check(set(v)=={'count','digest','changes'} and type(v['count']) is int and v['count']>=0
                  and re.fullmatch('[0-9a-f]{64}',v['digest']) and len(v['changes'])==3
                  and all(type(x) is int and x>=0 for x in v['changes']))
            clean &= v['changes']==ZERO and v['count']==(620 if k=='protected' else 271)
    totals = {k:sum(r[k] for r in rows) for k in FIELDS}
    totals['socket_events'] += hits
    ok = (mode=='full' and len(rows)==24 and 'parent' in names and clean and before==after
          and all(r['exit_code']==0 and r['passed'] for r in rows)
          and not any(totals[k] for k in FIELDS[1:5]))
    return dict(mode=mode, verdict='GO' if ok else 'NO_GO', suites=len(rows), rows=rows,
                before=before, after=after, controller_events=hits, api_calls=0, cny='0.00', **totals)

def smoke():
    row = run_suite_fixture()
    row['ms'] = 0
    snap = integrity()
    return summary([row],snap,snap,'synthetic',len(events))

def run_suite_fixture():
    return dict(name='synthetic',**execute(ROOT/'smoke.py'))

def synthetic():
    snap = integrity()
    return summary([dict(name='synthetic',exit_code=0,**{k:int(k=='passed') for k in FIELDS})],
                   snap,snap,'synthetic')

def render(s):
    title = '寒假开跑 · '+s['verdict']+' / '+s['mode']
    color = '#00694f' if s['verdict']=='GO' else '#a63227'
    total = sum(s[k] for k in FIELDS[:4])
    times = sorted(r['ms'] for r in s['rows']) or [0]
    cards = [f"套件 {s['suites']}",f"通过 {s['passed']}/{total} · {s['passed']/max(total,1):.2%}",
             f"失败 {s['failed']} · 错误 {s['errors']} · 跳过 {s['skipped']}",
             f"Socket {s['socket_events']} · API 0 · ¥0.00",
             f"保护文件 {s['after']['protected']['count']}",
             f"耗时 ms · 最短 {times[0]} / P50 {times[(len(times)-1)//2]} / 最长 {times[-1]} / 总计 {s['ms']}"]
    table = [['套件','通过','失败','错误','跳过','Socket','毫秒','退出码']]
    table += [[str(r[k]) for k in ('name',*FIELDS,'exit_code')] for r in s['rows']]
    md = ['# '+title,'',' · '.join(cards),'']
    doc = [f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>{title}</title><style>
body{{margin:4% auto;width:92%;max-width:1100px;font:16px/1.6 system-ui;color:#182d40}}
h1{{background:{color};color:white;border-radius:12px;padding:16px}}
section{{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:20px}}
b{{padding:12px;background:#edf3f6;border-radius:8px}}
table{{width:100%;border-collapse:collapse;text-align:right}}
tr:nth-child(odd){{background:#eff5f7}}td,th{{padding:6px}}td:first-child,th:first-child{{text-align:left}}
@media print{{body{{font-size:10pt;width:100%}}h1{{color:black;background:white}}tr{{break-inside:avoid}}}}
</style><body><h1>{title}</h1><section>""",*['<b>'+c+'</b>' for c in cards],'</section><table>']
    for i,row in enumerate(table):
        tag = 'td' if i else 'th'
        doc.append('<tr>'+''.join(f'<{tag}>{html.escape(x)}</{tag}>' for x in row)+'</tr>')
        md.append('| '+' | '.join(row)+' |')
        if not i:
            md.append('|'+'---|'*len(row))
    doc.append('</table></body></html>')
    return {JSON:encode(s),MD:('\n'.join(md)+'\n').encode(),HTML:('\n'.join(doc)+'\n').encode()}

def manifest(hashes):
    meta = dict(version='1.0',files=hashes)
    return encode(dict(meta,checksum=sha(encode(meta))))

def bundle(s):
    data = render(s)
    data[MAN] = manifest({k:sha(v) for k,v in data.items()})
    return data

def read(p):
    check(plain(p) and p.is_file() and p.stat().st_nlink==1)
    return p.read_bytes()

def verify(d):
    d = target(d)
    check({p.name for p in d.iterdir()}=={MAN,JSON,MD,HTML})
    data = {p.name:read(p) for p in d.iterdir()}
    s = json.loads(data[JSON])
    expected = (synthetic() if s['mode']=='synthetic' else
                summary(s['rows'],s['before'],s['after'],s['mode'],s['controller_events']))
    check(bundle(expected)==data)
    if expected['verdict']=='GO':
        check([r['name'] for r in s['rows']]==list(discover()))
        for k,v in baseline().items():
            check(sha(encode(v))==s['before'][k]['digest'])
    return s

def rollback(d,dry=False):
    d = target(d)
    raw = read(d/MAN)
    hashes = json.loads(raw)['files']
    check(set(hashes)=={JSON,MD,HTML} and raw==manifest(hashes))
    check(all(isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) for v in hashes.values()))
    paths = [d/k for k,v in hashes.items() if plain(d/k) and sha(read(d/k))==v]
    paths.append(d/MAN)
    if not dry:
        for p in paths:
            p.unlink()
    return [p.name for p in paths]

def prepare(d,force):
    d = target(d)
    if d.exists() and any(d.iterdir()):
        check(force)
        verify(d)
    return d

def save(d,s,force=False):
    d = prepare(d,force)
    d.mkdir(parents=True,exist_ok=True)
    for name,data in bundle(s).items():
        p = d/name
        if plain(p):
            check(force and p.stat().st_nlink==1)
        with p.open('wb' if force else 'xb') as f:
            f.write(data)
        check(read(p)==data)

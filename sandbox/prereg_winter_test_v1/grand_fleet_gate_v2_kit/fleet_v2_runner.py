"""Isolated real top-level tests, with timings only in stderr."""
import isolation as g
import inventory as reg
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
            if name=='parent':
                g.need('suite socket.events: 0 API=0 CNY=0.00' in proc.stdout)

    except Exception:
        row["exit_code"]=125
        traceback.print_exc()
    print('RESULT',json.dumps(row), 'seconds=%.3f'%(time.perf_counter()-start),file=sys.stderr,flush=True)
    return row


from concurrent.futures import ThreadPoolExecutor
from snapshot import snapshot,compare,require
from cross_kit_audit import cross_kit_audit,MARK,NOTICE,encode

COUNTS=(33,15,34,10,37,11,35,19,69,58,44,37,35,31,49,71,58,55,16,57,32,8,71,72,9,31,12,56,13,31,4,25,42,14,63,27,14)
RECEIPT=g.ROOT/'verified_fleet.json'

def validated(rows):
    require(len(rows)==len(reg.REG)==len(COUNTS)==37 and sum(COUNTS)==1298)
    for row,(name,script),n in zip(rows,reg.REG.items(),COUNTS):
        expected=dict(name=name,script=script,total=n,passed=n,failed=0,skipped=0,exit_code=0,socket_events=0)
        require(encode(row)==encode(expected),'suite: '+name)
    require(not g.events,'offline')
    return dict(scope=MARK,notice=NOTICE,baseline=g.PIN,rows=rows,cross_kit_audit=cross_kit_audit(),
                total=sum(COUNTS),passed=sum(r['passed'] for r in rows),failed=0,skipped=0,
                socket_events=0,api_calls=0,cost_cents=0,verdict='GO')

def preflight():
    base=g.baseline()
    current=snapshot()
    print('development -> before',compare(base,current),flush=True)
    require(current==base and len(current['protected'])==620,'baseline drift')
    return current

def finish(before):
    after=snapshot()
    for stage,start in [('before -> after',before),('development -> after',g.baseline())]:
        print(stage,compare(start,after),flush=True)
        require(start==after,'drift')

def scan():
    before=preflight()
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows=list(pool.map(run,reg.REG))
        data=validated(rows)
    finally:
        finish(before)
    g.check(RECEIPT).write_bytes(encode(data))
    require(RECEIPT.read_bytes()==encode(data))
    print('37/37 1298/1298 socket_events=0 api_calls=0 ¥0.00')
    return data

def receipt():
    raw=g.check(RECEIPT).read_bytes()
    require(g.sha(raw)=='cf41657f8f8e9fb4ac64d3df55845bc08b8c1e444179e2b911075a926055a581','unverified receipt')
    data=validated(json.loads(raw)['rows'])
    require(raw==encode(data),'receipt mismatch')
    return data

if __name__=='__main__':
    scan()
"""从本包运行，生成合流日志与中文验收报告。"""
from downgrade_engine import ROOT, EVENTS, SCOPE, NOTICE, scenarios
from cli import products, inspect, OUT
import contextlib, subprocess, tempfile, traceback, re
from unittest.mock import patch
import sys,os,json,hashlib,stat
from pathlib import Path
def sha(b): return hashlib.sha256(b).hexdigest()
def scan():
    skip={'claim_evidence_matrix_kit','winter_intake_validator_kit','outcome_downgrade_kit','held_out','test'}
    def walk(p):
        if getattr(p.lstat(),'st_file_attributes',0)&1024 or p.is_symlink(): raise ValueError(p)
        if p.is_dir():
            for f in sorted(p.iterdir()):
                if f.name.lower() not in skip: yield from walk(f)
        else: yield p.relative_to(S).as_posix(),sha(p.read_bytes())
    a=dict(pair for name in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2',P.name+'/PREREGISTRATION_PROTOCOL.md') for pair in walk(S/name))
    return {'protected':a,'parent':dict(walk(P))}

P = ROOT.parent
S = P.parent
LOG = ROOT/'outcome_downgrade_verification.log'
REPORT = ROOT/'REPORT_FOR_GEMINI_OUTCOME_DOWNGRADE.md'
BASELINE = json.loads((ROOT/'baseline.json').read_bytes())
PY = [sys.executable,'-B','-X','utf8']
# Presence of network attempts fails the child even if a library catches the error.
HOOK = """import sys, runpy
events=[]
def guard(event,args):
    if event.startswith(('socket.', 'urllib.', 'http.client.')):
        events.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)
sys.argv=sys.argv[1:]
try:
    runpy.run_path(sys.argv[0],run_name='__main__')
finally:
    print('socket_events=0 api_calls=0' if not events else events)
    if events: raise SystemExit(9)
"""
def run(cwd, args, code=0):
    cmd = PY+['-c',HOOK]+args.split()
    r = subprocess.run(cmd,cwd=cwd,encoding='utf8',capture_output=True)
    print('cwd=',cwd,'$ PY -c HOOK',args,'exit=',r.returncode,
          '\nstdout:',r.stdout,'stderr:',r.stderr,flush=True)
    assert r.returncode==code and 'socket_events=0 api_calls=0' in r.stdout
    return r.stdout+r.stderr

def compare(label,a,b):
    for k in a:
        x,y = a[k],b[k]
        delta = [len(x.keys()-y.keys()),len(y.keys()-x.keys()),sum(x[n]!=y[n] for n in x.keys()&y.keys())]
        print(label,k,len(y),delta)
        assert delta==[0,0,0]

def parent(tmp):
    names = ['authoring_template_100.csv','mock_fixture.json'] + [
        n+'.py' for n in ('verify_p1','test_p1','test_prereg_stats','test_dual_blind',
        'schema','winter_guard','winter_cli','runner_skeleton','dual_blind','stats_export',
        'csv_to_jsonl','validate_test_set')]
    paths = [P.name+'/'+n for n in names]+['runs/dev_inputs.json','dryrun/clean_dev_v1/cases.jsonl']+[
        f'materials/{folder}/D{i:02}.json' for folder,num in
        [('dev',10),('dev_winter',100),('dev_winter_v2',100)] for i in range(1,num+1)]
    hashes = BASELINE['protected']|BASELINE['parent']
    for n in paths:
        b = (S/n).read_bytes()
        assert sha(b)==hashes[n]
        dst = tmp/n
        dst.parent.mkdir(exist_ok=True,parents=True)
        dst.write_bytes(b)
        assert sha(dst.read_bytes())==hashes[n]
        print('parent copy SHA256 OK',n,hashes[n])
    log = run(tmp/P.name,'verify_p1.py')
    assert 'Ran 33 tests ' in log and 'suite socket.events: 0' in log and 'OK' in log and 'skip' not in log.lower()
    print('parent 33/33 skipped=0')

CHECKS = ['cli.py verify','cli.py build --force','rollback.py','rollback.py --dry-run']
def state(out):
    return {p.name:(p.lstat().st_ino,p.lstat().st_mtime_ns,
                    os.readlink(p) if p.is_symlink() else p.read_bytes()) for p in out.iterdir()}

def reject(tmp,out,match=''):
    before = state(out)
    for cmd in CHECKS:
        assert match in run(tmp,cmd,2)
        assert state(out)==before

def exercise(tmp):
    for n in ('cli.py','rollback.py','downgrade_engine.py'):
        (tmp/n).write_bytes((ROOT/n).read_bytes())
        assert (tmp/n).read_bytes()==(ROOT/n).read_bytes()
    out = tmp/'example'/'out'
    run(tmp,'cli.py build')
    (out/'note.txt').write_bytes(b'note')
    (out/'other.bin').write_bytes(b'\x00\xff')
    original = state(out)
    run(tmp,'cli.py build',2)
    for cmd in CHECKS[:2]+CHECKS[3:]:
        run(tmp,cmd)
    assert original==state(out)
    for name,data in products().items():
        path = out/name
        assert path.read_bytes()==data
        print('APPEND',name)
        with path.open('ab') as f:
            f.write(b'!')
        reject(tmp,out,'篡改')
        print('MISSING',name)
        path.unlink()
        reject(tmp,out,'缺件')
        path.write_bytes(data)
    target = tmp/'target'
    path.rename(target)
    os.link(target,path)
    assert path.stat().st_nlink==2
    reject(tmp,out,'hardlink')
    print('hardlink REAL')
    path.unlink()
    try:
        path.symlink_to(target)
    except OSError as exc:
        print(repr(exc),exc)
        if getattr(exc,'winerror',None)!=1314:
            raise
        target.rename(path)
        orig = Path.lstat
        def fake(p):
            if p==path:
                return os.stat_result((stat.S_IFLNK,)+tuple(orig(p))[1:])
            return orig(p)
        before = state(out)
        with patch.object(Path,'lstat',fake):
            try:
                inspect(path)
            except ValueError as err:
                assert 'symlink' in str(err)
            else:
                raise AssertionError('symlink accepted')
        assert before==state(out)
        sym = 'symlink WinError 1314 SIMULATED'
    else:
        reject(tmp,out,'symlink')
        path.unlink()
        target.rename(path)
        sym = 'symlink REAL'
    print(sym)
    run(tmp,'rollback.py')
    assert state(out)=={n:original[n] for n in ('note.txt','other.bin')}
    run(tmp,'cli.py build')
    for name in products():
        old,new = original[name][2],(out/name).read_bytes()
        print('rebuild',name,sha(old),sha(new),old==new)
        assert old==new and sha(old)==sha(new)
    run(tmp,'cli.py verify')
    return sym

def readback(p):
    b = p.read_bytes()
    print('READBACK',p.relative_to(ROOT).as_posix(),len(b),sha(b),repr(b.decode('utf8').splitlines()[0]))

def main():
    print('PY=',PY,'HOOK=',HOOK)
    branch = subprocess.run(['git','branch','--show-current'],capture_output=True,encoding='utf8')
    print(branch)
    assert branch.returncode==0 and branch.stdout.strip()=='exp/winter100-dev'
    before = scan()
    assert len(before['protected'])==620
    compare('开发前→验收前',BASELINE,before)
    unit = run(ROOT,'test_downgrade_engine.py')
    count = int(re.search(r'Ran (\d+) tests',unit)[1])
    assert count>=45 and 'skip' not in unit.lower() and 'OK' in unit
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='p') as folder:
        parent(Path(folder))
    assert not Path(folder).exists()
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='k') as folder:
        sym = exercise(Path(folder))
    assert not Path(folder).exists()
    for d in (ROOT/'example',OUT):
        inspect(d,True)
    if not OUT.exists():
        run(ROOT,'cli.py build')
    run(ROOT,'cli.py verify')
    after = scan()
    compare('验收前→验收后',before,after)
    compare('开发前→验收后',BASELINE,after)
    assert not EVENTS and not list(ROOT.rglob('*.pyc'))
    print('socket_events=0 api_calls=0 ¥0.00 pyc=0 temp=0')
    history = LOG.read_text(encoding="utf8")
    prior = ("首次隔离回归缺 cases.jsonl，已补复制并校验。" if "FileNotFoundError:" in history else "") + ("沙箱 os.link 曾报 WinError 5，已保留原始日志；下列链接结果来自重跑。" if "[WinError 5]" in history else "")
    report = f"""# 寒假实测结果分叉与论文论点降档｜离线验收

{SCOPE}

{NOTICE}

## 裁决速览

|情景|模拟 arXiv 裁决|给张子卿老师的建议|
|---|---|---|
"""
    for r in scenarios():
        report += f"|{r['id']} {r['title']}|{r['arxiv']}|{r['mentor']}|\n"
    report += f"""
## 判定与复现

- 输入：downgrade_engine.decide(**BASE)，以具名参数替换合成值。n 为分层双盲条数，real_holdout 仅是假设。worst、best 为错配方向对比量的两界，夹住或触及 threshold 即收窄；不按 U 占比单独定性。status 为三级状态，detail 保留 QUALIFIED_BOUND_SENSITIVE。
- 270 条、κ 和 α 双达 0.80 且假设完成真实留出才可进入放行判断。HOLD 优先。GO 不代表实际投稿许可。
- CPython {sys.version.split()[0]}，在本包 PowerShell 先设 $env:PYTHONHASHSEED='0'，以 python -B -X utf8 依次运行 acceptance.py、cli.py verify。首次 cli.py build；已有完整产物用 cli.py build --force 幂等校验。rollback.py --dry-run 预检，rollback.py 仅删完整五件套，之后重新 build。
- 清单自哈希为删除 self_sha256 后按 cli.encode 序列化的 SHA-256。校验以当前引擎重新生成的字节为准。
- 单测 {count}/{count}，父级隔离副本 33/33，均零跳过。保护 620、父目录 {len(after['parent'])} 文件，开发前→验收前、验收前→验收后、开发前→验收后删除/新增/变化均 [0,0,0]。
- 隔离副本逐件追加和缺件共 40 次拒绝，退出 2 且现场不变。重复构建 2，合法强制与验证 0。预演无删除，真回滚保留 note.txt 和 other.bin，重建 5/5 字节与哈希相同。
- {prior}hardlink REAL；{sym}。模拟仅表示 lstat 分支测试，不等同真实链接。
- socket_events=0，api_calls=0，¥0.00；零 pyc，随机临时目录已清理。命令、输出及文件摘要见 outcome_downgrade_verification.log。
"""
    inspect(REPORT)
    REPORT.write_bytes(report.encode())
    for p in sorted(ROOT.iterdir()):
        if p.is_file() and p!=LOG:
            readback(p)
    for name in products():
        readback(OUT/name)
    print('PASS exit=0')

if __name__=='__main__':
    os.chdir(ROOT)
    inspect(LOG)
    with LOG.open('a',encoding='utf8',newline='\n') as stream, contextlib.redirect_stdout(stream):
        print('acceptance',sys.orig_argv,sys.version)
        try:
            main()
        except BaseException:
            traceback.print_exc(file=stream)
            print('FAIL exit=1')
            raise
    with LOG.open('a',encoding='utf8',newline='\n') as stream, contextlib.redirect_stdout(stream):
        print('pre-append log snapshot:')
        readback(LOG)
    readback(LOG)

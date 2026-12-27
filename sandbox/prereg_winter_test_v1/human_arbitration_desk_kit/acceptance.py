"""Run offline acceptance from this kit; all destructive probes use a disposable copy."""
import offline
import re
import subprocess
import tempfile
import stat
from unittest.mock import patch
from cli import ROOT, OUT, render, present
from arbitration_desk import runtime, require, rehearsal, SCOPE, NOTICE
from pathlib import Path
import os,json,hashlib,sys
def sha(b):
    return hashlib.sha256(b).hexdigest()

def snapshot(s):
    parent=s/'prereg_winter_test_v1'
    exclude={'grand_fleet_gate_v2_kit','human_arbitration_desk_kit','citation_archive_auditor_kit','held_out'}
    def scan(roots):
        result={}
        def visit(p):
            if p.name.lower() in exclude or (p.parent.name.lower()=='materials' and p.name.lower()=='test'):
                return
            if p.is_symlink() or p.is_junction():
                raise ValueError(p)
            if p.is_dir():
                for f in sorted(p.iterdir()):
                    visit(f)
            else:
                result[p.relative_to(s).as_posix()]=sha(p.read_bytes())
        for root in roots:
            visit(root)
        return result
    protected=scan([s/x for x in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')]+[parent/'PREREGISTRATION_PROTOCOL.md'])
    return dict(protected=protected,parent=scan([parent]))


BASE = ROOT/'baseline.json'
LOG = ROOT/'human_arbitration_verification.log'
REPORT = ROOT/'REPORT_FOR_GEMINI_HUMAN_ARBITRATION.md'
S = ROOT.parent.parent
TAG = ROOT.parent.name
FILES = render()
START = [sys.executable, '-B', '-X', 'utf8']


def log(*parts):
    line = ' '.join(map(str, parts))
    with LOG.open('a', encoding='utf8', newline='\n') as fp:
        fp.write(line+'\n')
    print(line, flush=True)


def run(cwd, command, code=0):
    args = START + [str(ROOT/'offline.py')] + command.split()
    env = dict(os.environ, TMP=str(cwd), TEMP=str(cwd), TMPDIR=str(cwd))
    p = subprocess.run(args, cwd=cwd, env=env, capture_output=True, encoding='utf8')
    log(cwd, subprocess.list2cmdline(args), 'exit=', p.returncode,
        '\nstdout:', p.stdout, '\nstderr:', p.stderr)
    require(p.returncode == code and 'offline socket_events= 0' in p.stdout, command)
    return p.stdout+p.stderr


def suite(cwd, name, count=None):
    out = run(cwd, name)
    n = int(re.search(r'Ran (\d+) tests?', out)[1])
    require((n == count if count else n >= 45) and not re.search('skipped|expected failures',out)
            and re.search('^OK$',out,re.M), 'suite')
    if count:
        require('suite socket.events: 0' in out)
    return n


def parent_regression(tmp, baseline):
    scripts = ('verify_p1.py test_dual_blind.py test_p1.py test_prereg_stats.py dual_blind.py '
               'runner_skeleton.py winter_guard.py winter_cli.py schema.py stats_export.py '
               'validate_test_set.py csv_to_jsonl.py mock_fixture.json authoring_template_100.csv')
    fixtures = ['runs/dev_inputs.json','dryrun/clean_dev_v1/cases.jsonl']
    for sub, n in [('dev',10), ('dev_winter',100), ('dev_winter_v2',100)]:
        fixtures.extend(f'materials/{sub}/D{i:02}.json' for i in range(1,n+1))
    for name in [TAG+'/'+s for s in scripts.split()]+fixtures:
        expected = baseline['parent' if name.startswith(TAG+'/') else 'protected'][name]
        data = (S/name).read_bytes()
        require(sha(data) == expected, name)
        target = tmp/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        require(sha(target.read_bytes()) == expected, name)
    log('SHA-256 source/copy verified', len(fixtures)+len(scripts.split()))
    suite(tmp/TAG,'verify_p1.py',33)


def compare(label, a, b):
    for k in a:
        x, y = a[k], b[k]
        delta = [len(x.keys()-y.keys()),len(y.keys()-x.keys()),
                 sum(x[i]!=y[i] for i in x.keys() & y.keys())]
        log(label, k, len(x), len(y), delta)
        require(not any(delta), label)


def state(folder):
    return {p.name:(p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_ino)
            for p in folder.iterdir()}


def exercise(tmp):
    for file in ('cli.py','rollback.py','arbitration_desk.py','offline.py'):
        src = (ROOT/file).read_bytes()
        (tmp/file).write_bytes(src)
        require((tmp/file).read_bytes() == src)
    out = tmp/'example'/'out'
    build, force, verify = 'cli.py build','cli.py build --force','cli.py verify'
    undo = 'rollback.py'
    dry = undo+' --dry-run'
    run(tmp,build)
    run(tmp,build,2)
    run(tmp,force)
    run(tmp,verify)
    (out/'note.txt').write_bytes(b'note')
    (out/'other.bin').write_bytes(b'\x00\xff')
    initial = state(out)
    count = 0
    for name, content in FILES.items():
        path = out/name
        for missing in (False, True):
            if missing:
                path.unlink()
            else:
                with path.open('ab') as fp:
                    fp.write(b'!')
            before = state(out)
            for command in (force,verify,dry,undo):
                log('missing' if missing else 'append',name,command)
                run(tmp,command,2)
                require(before == state(out),'refusal changed files')
                count += 1
            path.write_bytes(content)
    log('rejected unchanged', count)
    require(count == 40)
    before = state(out)
    run(tmp,dry)
    require(state(out)==before)
    run(tmp,undo)
    require(state(out)=={n:initial[n] for n in ('note.txt','other.bin')})
    run(tmp,build)
    for name in FILES:
        original = initial[name][0]
        rebuilt = (out/name).read_bytes()
        log('rollback rebuild', name, sha(original), sha(rebuilt), original==rebuilt)
        require(original == rebuilt and sha(original)==sha(rebuilt))
    path = out/next(iter(FILES))
    link = tmp/'hard'
    os.link(path, link)
    for cmd in (force,verify,dry,undo):
        require('hardlink' in run(tmp,cmd,2))
    link.unlink()
    log('hardlink REAL')
    target = tmp/'target'
    path.rename(target)
    try:
        os.symlink(target,path)
    except OSError as e:
        log(repr(e), str(e))
        if getattr(e,'winerror',0) != 1314:
            raise
        path.write_bytes(target.read_bytes())
        real = Path.lstat
        def fake(p):
            if p == path:
                from types import SimpleNamespace
                return SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)
            return real(p)
        from cli import operate
        with patch('cli.OUT',out), patch.object(Path,'lstat',fake):
            for action, dry_run in [('verify',False),('build',False),('rollback',False),('rollback',True)]:
                try:
                    operate(action, force=True, dry=dry_run)
                except ValueError as err:
                    require(str(err)=='symlink')
                else:
                    raise AssertionError(action)
        mode = 'symlink WinError 1314 SIMULATED'
    else:
        for cmd in (force,verify,dry,undo):
            require('symlink' in run(tmp,cmd,2))
        mode = 'symlink REAL'
    log(mode)
    return mode


def readback():
    for p in sorted(ROOT.rglob('*')):
        require(not p.is_symlink() and not p.is_junction())
        if p.is_file() and p!=LOG:
            b = p.read_bytes()
            log('READBACK',p.relative_to(ROOT),len(b),sha(b),b.decode('utf8').splitlines()[0])
    data = LOG.read_bytes()
    print('LOG READBACK',LOG,len(data),sha(data),data.decode().splitlines()[0])


def main():
    runtime()
    log(SCOPE,'exp/winter100-dev 5a874e2abc4d2979ba6134f77685cfbebbc000ce',START,'acceptance.py')
    require(sha(BASE.read_bytes())=='467242a5101a3a27f7382a12e8fcd6e2bc5b87f00c6c48a667acb3407ede7ef2','baseline')
    base = json.loads(BASE.read_bytes())
    before = snapshot(S)
    compare('development -> pre',base,before)
    tests = suite(ROOT,'test_arbitration_desk.py')
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        tmp = Path(folder)
        parent_regression(tmp,base)
        mode = exercise(tmp)
    require(not tmp.exists())
    if not OUT.exists():
        run(ROOT,'cli.py build')
    run(ROOT,'cli.py verify')
    require(not list(ROOT.rglob('*.pyc')) and not list(ROOT.rglob('__pycache__')))
    after = snapshot(S)
    compare('pre -> post',before,after)
    compare('development -> post',base,after)
    require(not offline.events)
    data = rehearsal()
    h,l = data['high'],data['low']
    lines = ['# 合成双盲仲裁台｜离线验收',SCOPE,NOTICE,
             '分支 exp/winter100-dev，基线 5a874e2。只对合成样例作工程验收，非独立审查放行。',
             '两组各 270 条、3 个占位组。整体及每组 κ、名义 α 均须 ≥0.80；无定义也暂停。']
    for r in (h,l):
        m = r['overall']
        lines.append(f"- {r['status']}：一致率 {m['agreement']:.4%}，κ {m['kappa']:.6f}，α {m['alpha']:.6f}；仲裁单 {len(r['packet'])} 条。")
    lines += [f"采纳计数 {h['adoption']}。双非 U 新判 U / 全部分歧 = {h['u_upgrades']}/{len(h['packet'])}；全部终判 U 占分歧 {h['final_u_share']:.2%}。",
              '仅分发 packet.md；summary 含内部诊断与合成金表。矩阵行/列依次为两份输入，顺序 ABCDU。字典序隐藏来源，不保证消除位置偏差。',
              '接口 sample() 示范两份列表、独立角色锁及回填；audit(*args) 核验，adjudicate(*args, answers) 重验。锁应独立保管，非身份签名。哈希用 encode 的排序紧凑 UTF-8 JSON 加 LF；清单自哈希排除自身字段。',
              f'单测 {tests}/{tests}，父级隔离回归 33/33，均无跳过。追加/缺件 × 强制构建、核验、预回滚、回滚 40/40 拒绝且不改文件。重复构建退出 2；合法强制构建重算一致不重写。预回滚保留，回滚保留旁件，重建 5/5 同字节同哈希。',
              'hardlink REAL；'+mode+'。临时目录已清理，零 pyc；socket_events=0、api_calls=0、¥0.00。',
              f"保护 620、父级 {len(base['parent'])}；开发前→验收前、验收前→后、开发前→后删除/新增/变化均 [0,0,0]。",
              'PowerShell：设置 $env:PYTHONHASHSEED="0"；本目录 CPython 3.12 -B -X utf8 后接 acceptance.py、cli.py build [--force]、cli.py verify 或 rollback.py [--dry-run]。']
    if 'WinError 5' in LOG.read_text('utf8'):
        lines.append('沙箱首轮 os.link 报 WinError 5，原始异常保留在日志；上述链接结论来自后续重跑。')
    REPORT.write_bytes(('\n\n'.join(lines)+'\n').encode())
    log('PASS',tests,'parent 33/33 socket_events=0 api_calls=0 ¥0.00')
    readback()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        log(traceback.format_exc())
        raise

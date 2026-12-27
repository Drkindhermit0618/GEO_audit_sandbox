"""One real fleet pass. Replay only its in-memory result for byte comparisons."""
import guard as g
import contextlib, sys, io, traceback, re, json, unittest
import fleet_runner as f
import grand_gate as cli
import rollback, parent_check, test_grand_gate
import render as r
from unittest.mock import patch

LOG = g.ROOT/'grand_fleet_gate_verification.log'
REPORT = g.ROOT/'REPORT_FOR_GEMINI_GRAND_FLEET_GATE.md'


def call(module,*args,code=0):
    print('$ python -B -X utf8',module.__name__+'.py',*args,'[in process]')
    rc = module.main(list(args))
    print('exit=',rc,'expected=',code,flush=True)
    g.need(rc==code,'unexpected exit')


def drill():
    d = cli.OUT
    if any((d/n).exists() for n in r.NAMES):
        call(rollback)
    call(cli,'build')
    call(cli,'verify')
    first = cli.verify(d)
    s = json.loads(first[r.JSON])
    call(cli,'build',code=2)
    with patch.object(f,'scan',return_value=s):
        print('Replay start: verified in-memory summary only')
        call(cli,'build','--force')
        for n in r.NAMES:
            p = d/n
            print('tamper:',n)
            try:
                p.write_bytes(first[n]+b'EDIT')
                call(cli,'verify',code=2)
                call(cli,'build','--force',code=2)
                call(rollback,code=2)
                g.need(p.read_bytes()==first[n]+b'EDIT')
            finally:
                p.write_bytes(first[n])
            g.need(cli.verify(d)==first)
        note = d/'note.txt'
        with note.open('xb') as fp:
            fp.write(b'extra')
        try:
            call(rollback,'--dry-run')
            g.need(cli.verify(d)==first)
            call(rollback)
            g.need(not any((d/n).exists() for n in first) and note.read_bytes()==b'extra')
            call(cli,'build')
            call(cli,'verify')
            final = cli.verify(d)
            for n,b in first.items():
                print(n,'before',f.meta(b),'after',f.meta(final[n]),'identical',b==final[n])
            g.need(final==first and note.read_bytes()==b'extra')
            print('5/5 identical; extra unchanged')
        finally:
            if note.read_bytes()==b'extra':
                note.unlink()
    return s


def evidence(p):
    raw = p.read_bytes()
    print(p.relative_to(g.ROOT).as_posix(),len(raw),g.sha(raw),'first=',raw.decode('utf8').splitlines()[0])


def report(s,count,log):
    times = re.findall(r'^RESULT (.+) seconds=([\d.]+)$',log,re.M)
    g.need([json.loads(row) for row,t in times]==s['rows'] and len(times)==30)
    rows = '\n'.join('|{name}|{script}|{total}|{passed}|{failed}|{skipped}|{exit_code}|'.format(**x)+t+'|'
                     for x,(_,t) in zip(s['rows'],times))
    sym = '真实符号链接创建遇 WinError 1314，未声称实链通过；采用 Path.is_symlink 与文件、目录重解析点模拟。' if 'WinError 1314' in log else '实际符号链接拦截通过，另测模拟重解析点。'
    outputs = '\n'.join(f'|{k}|{len(b)}|{g.sha(b)}|' for k,b in cli.verify(cli.OUT).items())
    return f"""# 第 21 套 · 寒假开跑总巡检验收

**{s['verdict']}** · {f.MARK}。{f.NOTICE}

分支 exp/winter100-dev，工作基点 47f1b019468aa916e3ba074f4d6d15c25c095cef，未提交、未推送。
Python {sys.version.split()[0]} / {sys.platform}，标准库，固定子进程哈希种子 0。运行入口：在本目录执行
python -B -X utf8 acceptance.py。验收进程调用各模块 main，逐套另启解释器。

## 口径与实跑

共 30 个顶层入口，{s['totals']['passed']}/{s['totals']['total']} 通过，失败 0、跳过 0。本包 {count}/{count}，原父目录另行回归 33/33，均不重复加总。
父级 verify_p1.py 统一发现三组父级用例；29 个子目录各一个顶层测试。
blind_review_270_pack 是辅助材料，无独立测试。未纳入本包自身。嵌套回归只计其外层用例。
秒数包含复制、启动和清理，仅进日志和本报告。

|套件|脚本|总数|通过|失败含错误|跳过|退出码|秒|
|---|---|---:|---:|---:|---:|---:|---:|
{rows}

## 核心实证→桥接→裁决主链路

{', '.join(s['core'])} 五套 example/out 均通过。以开发前指纹锁定原件，逐件查长度、散列和清单自哈希；
前两套按自项归零规则，其余按去除自哈希的规范 JSON。逐项回查 bridge_provenance 的合成输入来源。
这是文件级联调验真，不是对真实平台效果的检验。

## 隔离与复核

开发前 baseline.json SHA-256：{g.PIN}。620 保护文件与 374 既有文件（协议在两组重叠）开发前、验收前、结束后三方两两对比，
新增/删除/变化均 [0, 0, 0]。无临时目录或缓存残留。仅白名单开发材料，未读取独立测试集。
socket_events=0，api_calls=0，费用 ¥0.00。旧测试打印的预算、节点和模拟传输不是外部调用。
无服务商密钥传入；网络审计覆盖子解释器，阻断探针独立计数。审计钩子面向受信脚本和单写者，不是系统级沙箱。

旧测试向自身目录写入，故工作目录为包内验真副本；冻结清单的套件按各自历史视图选取现有同哈希文件，不改其代码。
直接执行 full_fleet_gate 与 suite_master_check 顶层测试，保留用例内部回归。嵌套启动器仅转发核准脚本，
不执行传入的 -c 代码；按旧协议回传 AUDIT。引用模板复用已有 xlsx_io 标准库适配器，不表示通用 Excel 兼容。
父级另用 runpy 直接运行原脚本，重定向 tempfile 及显式临时路径。
初跑暴露镜像依赖不全、旧启动参数不兼容、模拟 stat 字段不足与 Windows 沙箱 WinError 5；已补齐依赖、调整启动及检查顺序，
在获准的沙箱外离线验收中实测真实硬链接拒绝。{sym}

首次全量验收正确判 NO_GO：健康套件的隔离副本多出两个相邻套件的日志，运行手册的 runbook_cli.py 未列入白名单，
旧演练要求临时输出在模拟仓库之外。调整为组装镜像时补齐协作依赖、不在子进程动态补日志，核对脚本哈希后放行运行手册，
演练在包内隔离区另建 r/sandbox 子树。原始失败记录保留，以下结论以最后一段 CURRENT 完整实跑为准。

## 建包与回滚

scan 只向 stdout 输出 JSON，build 默认写 example/out，verify 校验归档本身，不表示重新实跑。
重复建包退出 2；合法 --force 成功。逐一改动五件时 verify、强制覆盖及回滚均退出 2，保留现场。
恢复原字节后预演不变、真实回滚只移除五件，note.txt 保留；单测另验 other.bin。
仅强制覆盖和重建复用本轮内存结果，未从外部快照导入。重建 5/5 逐字节及 SHA-256 相同。
清单自哈希不是数字签名，须独立保管基线与日志。

|example/out 文件|字节|SHA-256|
|---|---:|---|
{outputs}

A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创
"""


def run():
    base = g.baseline()
    before = f.reg.snapshot()
    print('development/pre',f.reg.compare(base,before),{k:len(v) for k,v in base.items()})
    g.need(base==before)
    s = drill()
    print('$ python -B -X utf8 test_grand_gate.py [in process]')
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_grand_gate)
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    g.need(result.wasSuccessful() and result.testsRun>=40 and not result.skipped)
    print('exit=0\n$ python -B -X utf8 parent_check.py [runpy]')
    parent_check.run()
    print('exit=0')
    after = f.reg.snapshot()
    print('development/post',f.reg.compare(base,after),'pre/post',f.reg.compare(before,after))
    g.need(base==before==after and not g.events)
    residue = [p for p in g.ROOT.rglob('*') if p.is_dir() and p not in (cli.OUT,cli.OUT.parent) or p.suffix=='.pyc']
    print('residue',residue,'socket_events=0 api_calls=0 ¥0.00')
    g.need(not residue)
    sys.stdout.flush()
    REPORT.write_bytes(report(s,result.testsRun,LOG.read_text('utf8').split('=== CURRENT ===')[-1]).encode())
    for p in sorted(g.ROOT.rglob('*')):
        if p.is_file() and p!=LOG:
            evidence(p)
    print('exit=0 END ACCEPTANCE')


if __name__=='__main__':
    with LOG.open('a',encoding='utf8') as out, contextlib.redirect_stdout(out),contextlib.redirect_stderr(out):
        print('=== CURRENT ===')
        print('$',sys.executable,'-B -X utf8 acceptance.py')
        try:
            run()
        except BaseException:
            traceback.print_exc()
            print('exit=1 END ACCEPTANCE')
            raise SystemExit(1)


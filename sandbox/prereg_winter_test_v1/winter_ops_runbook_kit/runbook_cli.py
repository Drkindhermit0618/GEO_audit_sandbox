"""Winter100 进度体检、分阶段手账与付费前离线安检。"""
from safety import (KIT, ROOT, workspace, destination, check_output, publish,
                    need, events, dump, integrity)
import argparse
import html
import sys

NOTICE = '仅代表本地工程前序条件就绪，不触发真实联网调用'
STAGES = ['','四平台采集与双盲','五人出题与快照','预算、双模型与复核','论文与开源封箱']


def command(*words):
    return '& '+' '.join("'"+str(s).replace("'","''")+"'" for s in (sys.executable,'-B','-X','utf8','-S',*words))


def local(w,action,name,*args):
    return command(KIT/'runbook_cli.py',action,'--workspace',w,'--out-dir',w.with_name(w.name+'-'+name),*args)


def plan(w,tier,stage):
    from steps import steps,argv,ANS
    intro = ('PowerShell 逐条复制，检查 $LASTEXITCODE；非零立即停。每轮用全新独立目录，旧结果保留。'
             '先看状态，缺前序须补齐。四平台 2,160 条、270 双盲；正式 100 题、最多 9,600 条回答双审。'
             '不分发映射、原始引用或锁表。')
    if tier=='B':
        intro += ' B 档只预演 60 题成本，保留 100 题底稿；不满足正式配额，停止实跑、计分及正式发布。'
    rows = []
    for n in range(1,5):
        if stage not in ('all',str(n)):
            continue
        rows.append(dict(stage=n,title='先看缺口',command=local(w,'status',tier+str(n)+'-status')))
        for row in steps(tier):
            if row['stage']!=n:
                continue
            if row['script']==ANS and row['args'][0]=='prepare':
                rows.append(dict(stage=n,title='付费前五关，红灯即停。绿灯不是授权',command=local(w,'preflight','flight')))
            row['args'] = argv(row)
            row['command'] = command(KIT/'steps.py',w,row['script'],*row['args'])
            rows.append(row)
    return dict(tier=tier,stage=stage,instructions=intro,steps=rows)


def render(data):
    title = 'Winter100 · '+data['tier']+' 档操作手账'
    md = ['# '+title,data['instructions']]
    web = ['<!doctype html><html lang="zh"><meta charset="utf-8"><title>'+title+'</title>',
           '<style>body{font:16px/1.6 sans-serif;margin:auto;max-width:54rem;color:#153849}'
           'section{break-inside:avoid}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef5f6;padding:1em}'
           '@media print{body{font-size:10pt}pre{border:1px solid #aaa}}</style><body>',
           '<h1>'+title+'</h1><p>'+html.escape(data['instructions'])+'</p>']
    last = None
    for r in data['steps']:
        n = r['stage']
        if n!=last:
            h = f'阶段 {n} · '+STAGES[n]
            md.append('## '+h)
            web.append('<h2>'+h+'</h2>')
            last = n
        md.extend(['- [ ] '+r['title'],'```powershell\n'+r['command']+'\n```'])
        web.append('<section><label><input type="checkbox">'+html.escape(r['title'])+
                   '</label><pre>'+html.escape(r['command'])+'</pre></section>')
    return [dump(data),'\n\n'.join(md)+'\n','\n'.join(web)+'\n</body></html>\n']


def inspect(w,action):
    from safety import parent_ok
    if action=='preflight' and not parent_ok():
        fix = local(w,'plan','repair1','--stage','all')
        reason = '红灯 · 父目录或基线指纹不符，停止加载既有脚本。请从可信备份恢复后复检。'
        print(reason,fix)
        gates = [dict(title=reason,passed=False,repair_plan=fix)]
        gates.extend(dict(title=title+'：完整性阻断，未运行',passed=False,repair_plan=fix)
                     for title in ('题本','预算','盲审','实跑目录'))
        return 1,[dump(dict(passed=False,notice=NOTICE,checks=gates)),
                  '# 阻断，禁止付费\n\n'+reason+'\n\n'+fix+'\n']
    from checks import Evidence,passes
    ev = Evidence(w)
    if action=='status':
        rows = ev.status()
        lines = ['# 寒假执行进度','DONE 已核对 · READY 当前待办或需返工 · BLOCKED 先完成前序']
        for r in rows:
            lines.append('- [{}] 阶段 {} · {}：{}'.format('x' if r['state']=='DONE' else ' ',
                                                        r['stage'],r['title'],r['state']))
        return 0,[dump(dict(checkpoints=rows)),'\n\n'.join(lines)+'\n']
    gates = [('保护 620 项与既有套件：有漂移请从可信备份恢复，勿重建基线',integrity,'all'),
             ('100 题、五人合表、QA 与快照双签：按题号补齐后重新转换',ev.ready,'2'),
             ('预算预占 ¥971.52，硬上限 ¥1000：重做零重试预演',ev.budget,'3'),
             ('270 双盲锁与脱敏：核对独立原评、移出泄密文件并重新锁定',ev.locked,'1'),
             ('实跑目录：归档旧节点、锁库与下游产物，换干净工作区',ev.clean,'3')]
    green = True
    lines = []
    checks = []
    for i,(title,fn,stage) in enumerate(gates,1):
        ok = passes(fn)
        green &= ok
        fix = '' if ok else local(w,'plan','repair'+str(i),'--stage',stage)
        checks.append(dict(title=title,passed=ok,repair_plan=fix))
        lines.append(('绿灯 · '+title.split('：')[0] if ok else
                      '红灯 · '+title+'\n\n生成修复步骤：\n```powershell\n'+fix+'\n```'))
    verdict = '离线通行' if green else '阻断，禁止付费'
    md = '\n\n'.join(['# '+verdict,'绿灯'+NOTICE,*lines])+'\n'
    print(md)
    return int(not green),[dump(dict(passed=green,notice=NOTICE,checks=checks)),md]


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action',required=True)
    for key in ('status','plan','preflight'):
        p = sub.add_parser(key,allow_abbrev=False)
        p.add_argument('--workspace',required=True)
        p.add_argument('--out-dir',required=True)
        p.add_argument('--force',action='store_true')
        if key=='plan':
            p.add_argument('--plan-tier',choices=['A','B'],default='A')
            p.add_argument('--stage',choices=['1','2','3','4','all'],required=True)
    a = parser.parse_args(args)
    try:
        w,d = workspace(a.workspace),destination(a.out_dir)
        need(not (w.is_relative_to(d) or d.is_relative_to(w)),'报告与工作区须分离')
        kind = 'runbook' if a.action=='plan' else a.action
        check_output(d,kind,a.force)
        if kind=='runbook':
            code,bodies = 0,render(plan(w,a.plan_tier,a.stage))
        else:
            code,bodies = inspect(w,kind)
        publish(d,kind,bodies,a.force)
        print(d,'socket.events:',len(events),'API=0 ¥0.00')
        return code or int(bool(events))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
        print('拒绝：',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

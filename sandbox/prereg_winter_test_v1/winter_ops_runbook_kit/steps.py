"""仅执行计划中列出的离线步骤，参数须逐字匹配。"""
from safety import ROOT, KIT, baseline, safe, sha, workspace, need, events
import ast
import contextlib
import io
import os
import sys
import types

FRAME = 'platform_citations_kit/citations_to_frame.py'
COL = 'winter_collab_kit/collab_tool.py'
HINT = 'blind_hint_kit/hint_and_arb.py'
SNAP = 'snapshot_archive_kit/snapshot_tool.py'
ANS = 'answer_blind_kit/answer_blind_tool.py'
BUD = 'budget_sim_kit/budget_sim_cli.py'
WIN = 'winter_cli.py'
PAPER = 'paper_consistency_kit/consistency_cli.py'
LIMIT = '--multiplier 10 --cap 1000 --fuse 1000 --max-tokens 512'


def steps(tier):
    table = []

    def add(n, title, script, args):
        table.append(dict(stage=n, title=title, script=script, args=args.split()))

    add(1,'按引用模板 11 列准备 refs.csv，每平台 540 条，转为引用帧',FRAME,'refs.csv frame.jsonl')
    add(1,'分层抽取 270 条；private.json 仅协调员保管',WIN,'sample frame.jsonl blind')
    add(1,'提取线索；分发各自盲表，独立完成后收至根目录 A.csv、B.csv',HINT,
        'extract-hints blind/A.csv -o hints.jsonl')
    add(1,'锁定原评；PAUSE 停止，整批重盲评',WIN,'review blind/private.json A.csv B.csv lock.json')
    add(1,'生成分歧表，第三人裁定并补全 270 行 final.csv',HINT,
        'diff-arb A.csv B.csv --manifest blind/private.json -o diff.csv')
    add(1,'计算含 U 类上下界，自动保存 bounds.json',WIN,'bounds blind/private.json final.csv')
    add(2,'五人拆表，每人填写 20 题；快照放 snap/W001.txt 至 W100.txt',COL,
        'split-questions --template @template --out-dir parts')
    add(2,'收齐原名五表，核对固定列',COL,'merge-questions --in-dir parts --out merged.csv')
    add(2,'保留日期、条款和双签，回填快照摘要',SNAP,
        'fill-review --snap-dir snap --questions merged.csv --out filled.csv')
    add(2,'重算指纹，须通过 100/100',SNAP,'verify --snap-dir snap --questions filled.csv --out-md verify.md')
    add(2,'去捷径质检，必须逐题通过；仅生成报告不算合格','authoring_qa_kit/qa_check.py',
        '--input filled.csv --out-md qa.md --out-json qa.json')
    add(2,'转换并校验题本','csv_to_jsonl.py','filled.csv bank.jsonl --validate')
    add(2,'核验领域配额与开发池隔离',WIN,'guard bank.jsonl')
    add(3,'预算预演；零重试，预占不超过 ¥971.52，千元熔断',BUD,
        'simulate --questions '+('100' if tier=='A' else '60')+' --profile normal --retry 0 '+LIMIT+
        ' --out '+('budget' if tier=='A' else 'budgetB'))
    if tier=='A':
        add(3,'仅双模型干跑，模拟节点不可用于正式计分','model_adapter_kit/openai_adapter.py',
            'bank.jsonl --dry-run '+LIMIT+' --records-out demo.json')
        add(3,'人工停点：须另获授权并完成双模型实跑，独立导入 nodes.json；全量制盲',ANS,
            'prepare bank.jsonl nodes.json --run answers --seed 20270103')
        add(3,'分别填 answers/blind_A.csv、blind_B.csv；锁后在 answer_arbitration.csv 仲裁',ANS,
            'review --run answers --threshold 0.80')
        add(3,'编译全量标签，空筛另计',ANS,'compile --run answers')
        add(3,'按键对齐计分，核对 complete',WIN,'score bank.jsonl nodes.json answers/labels.json score')
        add(4,'仅导出论文五表','paper_tables_kit/export_paper_tables.py',
            '--stats score/stats.json --blind-lock lock.json --blind-bounds bounds.json --out-dir public')
        add(4,'将稿件保存为 draft.md，核对统计与口径',PAPER,
            'check-draft --draft draft.md --tables public --stats score/stats.json --metrics score/metrics.json --out-dir check')
        add(4,'逐表比对，警告也须人工处理',PAPER,'diff-tables --draft draft.md --tables public --out-dir diff')
        add(4,'严格扫描，只封存 public 两表，不自动发布','release_package_kit/release_audit.py',
            '--target public --strict-release --out-md audit.md --out-json audit.json')
    else:
        add(4,'仅初始化稿件规则；未获新协议批准不得出正式表或发布',PAPER,'init-rules --out-dir rulesB')
    return table


def argv(row):
    return [str(ROOT/'authoring_template_100.csv') if s=='@template' else s for s in row['args']]


def load_script(script):
    path = safe(ROOT/script)
    need(sha(path)==baseline()['parent'][script], '入口漂移')
    tree = ast.parse(path.read_bytes(), str(path))
    if script in (FRAME,COL):
        # 仅 CSV 分支。跳过 Excel 专用导入及其专用异常，不伪造第三方模块。
        tree.body = [n for n in tree.body if not (
            isinstance(n, ast.Import) and n.names[0].name in ('openpyxl','citations_to_frame')
            or isinstance(n, ast.ImportFrom) and n.module.startswith('openpyxl'))]
        for n in ast.walk(tree):
            if isinstance(n,ast.ExceptHandler) and isinstance(n.type,ast.Tuple):
                n.type.elts = [x for x in n.type.elts if not ast.unparse(x).startswith('openpyxl.')]
    mod = types.ModuleType(path.stem)
    mod.__file__ = str(path)
    exec(compile(tree,str(path),'exec'),vars(mod))
    return mod


def run(w,script,args):
    need(any(script==r['script'] and args==argv(r) for t in 'AB' for r in steps(t)), '不是计划命令')
    from safety import parent_ok
    need(parent_ok(), '既有套件指纹不符')
    mod = load_script(script)
    if script==BUD:
        mod.KIT = w
    if script==ANS:
        mod.ROOT = w
    sys.argv = [str(ROOT/script),*args]
    os.chdir(w)
    if script==WIN and args[0]=='bounds':
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc = mod.main()
        if not rc:
            with open('bounds.json','x',encoding='utf8') as f:
                f.write(buf.getvalue())
        return rc
    return mod.bridge(args) if hasattr(mod,'bridge') else mod.main()


if __name__=='__main__':
    try:
        code = run(workspace(sys.argv[1]),sys.argv[2],sys.argv[3:])
        sys.exit(code or int(bool(events)))
    except (ValueError,OSError,KeyError,IndexError) as e:
        sys.exit(str(e))

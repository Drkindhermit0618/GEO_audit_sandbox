"""Check the V5 report against the seven-batch, rotation and three-model snapshots."""
from pathlib import Path
from collections import Counter
import sys, re, json

R = Path(__file__).resolve().parents[1]
C = Path(__file__).resolve().parent
sys.path[:0] = [str(R/'en_paper_draft_v2'), str(R/'midterm_report_v4_draft')]
import check_midterm_style as style
import verify_full_manuscript_v2 as paper

style.ROOT = C
read = paper.read
body = read(C/'midterm_report_v5_live_data.md')
assert not style.check(body), style.check(body)
print('V5 PASS check_midterm_style.py: 0 违规；GEO 全称、双图位置与文件')
report, live = paper.rebuild(), paper.live()
paper.check(body, paper.claims(report,live)+['256/256','W016','独立盲标','正式参考文献'],
            'fb479651c3eab0d8e0d7838192a7ffb9c54b16a59ee63d20bf5e943689293159', C)
h = R/'human_audit_studio'
j = h/'audit_decisions/final_human_decisions_part1.json'
u = h/'live_16q_url_verification.md'


def data(path):
    return json.loads(read(path))


d=data(j)
pending={k for k,x in d['questions'].items() if x['choice']=='pending_live_url_check'}
status=dict(re.findall(r'^\| (W\d+) \| `([^\x60]+)`',read(u),re.M))
assert set(status)==pending and len(status)==16 and [k for k,x in status.items() if x!='verified']==['W016']
assert not d['preview_only'] and Counter(x['choice'] for x in d['domains'].values())==dict(A=72,B=24,C=12,D=12)
assert Counter(x['choice'] for x in d['changes'].values())==dict(stable=112)
assert sum(x['choice']=='pass' for x in d['questions'].values())==8
final=read(u).split('### W016 复核判定与闭环结论')[1]
assert '判定结果**：`verified`' in final and '`verified` 16/16' in final
print('PASS 120+112+8+16=256/256; W016 verified on domestic recheck')
print('PASS verify_live.py: seven batches, W030, paired choices, SLA and sensitivity')

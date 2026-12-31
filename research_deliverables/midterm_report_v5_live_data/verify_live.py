"""Check the V5 report against the thirteen-batch, rotation and three-model snapshots."""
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
import combine_live_13 as full

# Keep the V2 replay for W030, the fixed first two batches and controlled claims.
report, historical = paper.rebuild(), paper.live()
for name, expected in full.render().items():
    assert (full.A/name).read_bytes() == expected, name
live, changes = full.compute()
assert len(changes) == 9 and live['qianwen']['strict'] == 71


def audit_tokens(z):
    n, u, y, unknown = (z[k] for k in ('ab','pending','bad','U'))
    assert n == z['graded'] + u
    return [f"{z[k]:,}" for k in ('n','gov','ab','graded','pending','U')] + [
        str(z['answers']), str(z['answers']//4), f"{z['gov']/z['n']:.2%}",
        f"{y}/{n-u}={y/(n-u):.2%}",
        f"{z['wrong']}/{z['wrong_n']}={z['wrong']/z['wrong_n']:.2%}",
        f"{z['wide']}/{z['answers']}={z['wide']/z['answers']:.2%}",
        f"[{y/n:.2%}, {(y+u)/n:.2%}]",
        f"[{y/(n+unknown):.2%}, {(y+u+unknown)/(n+unknown):.2%}]"]


old = set(audit_tokens(historical['total']))
required = [x for x in paper.claims(report,historical) if x not in old]
z = live['total']
required += audit_tokens(z)
for key in ('trace','strict'):
    for den in ('trace_n','answers'):
        required.append(f"{z[key]}/{z[den]}={z[key]/z[den]:.2%}")
paper.check(body, required+['256/256','W016','独立盲标','正式参考文献'],
            "05a4494b8e9cf7ad6d514f73d52521e5aad28fec90024604160ec6916a6202b9", C)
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
print('PASS verify_live.py: thirteen batches, W030, paired choices, SLA and sensitivity')

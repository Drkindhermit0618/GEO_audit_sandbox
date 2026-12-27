"""Stable UTF-8 exports. No wall clock in the evidence bundle."""
import html, json
from fleet_runner import MARK, NOTICE, canonical, meta
from guard import sha

JSON, MD, TEX, HTML, MAN = ['grand_fleet_'+x for x in
    ('summary.json','tables.md','tables.tex','report.html','manifest.json')]
NAMES = (JSON,MD,TEX,HTML,MAN)
CSP = "default-src 'none'; style-src 'unsafe-inline'"
CREDIT = 'A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创'
ESC = {c:'\\'+c for c in '%&_#{}$'}
ESC.update({'~':r'\textasciitilde{}','\\':r'\textbackslash{}','^':r'\textasciicircum{}'})


def tex(s):
    return ''.join(ESC.get(c,c) for c in s)


def dump(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def bundle(s):
    status = s['verdict']
    color = '#08624e' if status=='GO' else '#ae3422'
    main = '核心实证→桥接→裁决主链路：'+('通过' if all(s['core'].values()) else '未通过')
    block = '阻塞项：'+('、'.join(s['blockers']) or '无')
    cost = 'socket_events={socket_events} · api_calls={api_calls} · ¥{:.2f}'.format(s['cost_cents']/100,**s)
    head = ['套件','测试脚本','总数','通过','失败','跳过','退出码']
    rows = [[str(r[k]) for k in ('name','script','total','passed','failed','skipped','exit_code')] for r in s['rows']]
    rows.append(['总计',str(len(rows))+' 套',*[str(s['totals'][k]) for k in ('total','passed','failed','skipped')], '—'])
    md = '\n'.join(['# 寒假开跑巡检 · '+status,MARK,NOTICE,main,block,cost,'',
                    '|'.join(head),'|'.join(['---']*7),*('|'.join(r) for r in rows),''])
    latex = '\n'.join([r'% XeLaTeX / ctex + booktabs',r'\begin{tabular}{llrrrrr}',r'\toprule',
             ' & '.join(head)+r' \\',r'\midrule',
             *(' & '.join(map(tex,r))+r' \\' for r in rows),r'\bottomrule',r'\end{tabular}',
             '% '+MARK+' '+status+' '+main,'% '+NOTICE,'% '+CREDIT,''])
    def tr(row,cell):
        return '<tr>'+''.join(f'<{cell}>{html.escape(x)}</{cell}>' for x in row)+'</tr>'
    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>寒假开跑巡检 · {status}</title>
<style>
body{{margin:4vw auto;padding:0 4vw;max-width:1080px;color:#183445;background:#f5f8f7;font:16px/1.6 system-ui}}
header{{border-top:5px solid {color};padding-top:16px}}b{{color:white;background:{color};padding:.2em .6em;border-radius:8px}}
strong{{color:{color};font-size:1.25rem}}section{{overflow:auto}}table{{width:100%;border-collapse:collapse;background:white;font:14px/1.5 monospace}}
th,td{{padding:9px;text-align:right;border-bottom:1px solid #dce6e8}}td:nth-child(-n+2),th:nth-child(-n+2){{text-align:left}}
thead,tbody tr:last-child{{background:#153747;color:white}}small{{letter-spacing:2px}}
@media print{{body{{margin:0;padding:0;background:white}}section{{overflow:visible}}table{{font-size:9pt}}td,th{{padding:3px}}tr{{break-inside:avoid}}b,thead,tbody tr:last-child{{background:white;color:black}}}}
</style></head><body><header><small>{MARK}</small><h1>寒假开跑巡检　<b>{status}</b></h1>
<strong>{main}</strong><p>{NOTICE}</p><p>{html.escape(block)}　{cost}</p></header>
<section><table><thead>{tr(head,'th')}</thead><tbody>{''.join(tr(r,'td') for r in rows)}</tbody></table></section></body></html>
"""
    data = {JSON:dump(s),MD:md.encode(),TEX:latex.encode(),HTML:page.encode()}
    m = dict(files={k:meta(v) for k,v in data.items()})
    m['self_sha256'] = sha(canonical(m))
    data[MAN] = dump(m)
    return data


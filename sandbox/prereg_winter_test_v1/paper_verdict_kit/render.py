"""Deterministic UTF-8 artefacts. Manifest hashes its canonical unsigned body."""
import html
import json
from guard import sha
from rules import CREDIT

SUMMARY, MD, TEX, HTML, MANIFEST = (
    'verdict_summary.json','verdict_tables.md','verdict_tables.tex',
    'verdict_report.html','verdict_manifest.json')
NAMES = (SUMMARY, MD, TEX, HTML, MANIFEST)


def encode(obj, canonical=False):
    if canonical:
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode()
    return (json.dumps(obj, ensure_ascii=False, indent=2)+'\n').encode()


def tex(text):
    special = {c:'\\'+c for c in '%&_#{}$'}
    special.update({'~':r'\textasciitilde{}','\\':r'\textbackslash{}','^':r'\textasciicircum{}'})
    return ''.join(special.get(c,c) for c in text)


def md(text):
    return html.escape(text).replace('\\','\\\\').replace('|',r'\|').replace('_',r'\_')


def render(v):
    mark = v['watermark']
    title = v['release_verdict']+' · '+('模拟' if v['simulated_tier'] else '正式')+'档位：'+v['tier']
    rows = [('柱','裁决','触发证据')]
    for key,p in v['pillars'].items():
        rows.append((key,p['status'],p['evidence']))
    notes = ['双盲质控：'+('；'.join(v['qa_failures']) or '通过（κ、α 均 ≥ 4/5）'),
             '需弱化：'+('、'.join(v['weaken']) or '无')]
    for prefix,key in [('允许','allowed_claims'),('禁止','forbidden_claims')]:
        notes.extend(prefix+'：'+line for line in v[key])
    markdown = [f'# {mark} ｜ 三柱裁决', '', title, '']
    latex = ['% '+mark, r'\noindent\textbf{'+tex(mark+' '+title)+r'}\par',
             r'\begin{tabular}{@{}lp{.29\linewidth}p{.54\linewidth}@{}}',r'\toprule']
    page = [f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{mark} · 三柱裁决</title><style>
body{{font:16px/1.65 system-ui;color:#162f43;max-width:64rem;margin:3rem auto;padding:1rem}}
header{{background:#163d54;color:white;padding:1rem;letter-spacing:.16em;font-weight:bold}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:.8rem;text-align:left;border-bottom:1px solid #adc0ce}}
th{{background:#eaf2f4}}li{{color:#146459}}.stop{{color:#982f22}}
@media print{{body{{margin:0;font-size:10pt}}header{{color:black;border:2px solid}}tr{{break-inside:avoid}}}}
</style></head><body><header>{mark} ｜ 三柱裁决</header><h2>{title}</h2><table>"""]
    for i,row in enumerate(rows):
        markdown.append('| '+' | '.join(map(md,row))+' |')
        latex.append(' & '.join(map(tex,row))+r' \\')
        tag = 'td' if i else 'th'
        page.append('<tr>'+''.join(f'<{tag}>{html.escape(x)}</{tag}>' for x in row)+'</tr>')
        if not i:
            markdown.append('|---|---|---|')
            latex.append(r'\midrule')
    latex += [r'\bottomrule', r'\end{tabular}\par']
    page.append('</table><ul>')
    for line in notes:
        markdown += ['', '- '+md(line)]
        latex.append(tex(line)+r'\par')
        css = 'stop' if line.startswith('禁止') else 'info'
        page.append(f'<li class="{css}">{html.escape(line)}</li>')
    page.append('</ul></body></html>')
    latex.append('% '+CREDIT)
    files = {SUMMARY:encode(v)}
    for name,lines in [(MD,markdown),(TEX,latex),(HTML,page)]:
        files[name] = ('\n'.join(lines)+'\n').encode()
    manifest = dict(watermark=mark, files={n:dict(bytes=len(b),sha256=sha(b)) for n,b in files.items()})
    manifest['self_sha256'] = sha(encode(manifest, canonical=True))
    files[MANIFEST] = encode(manifest)
    return files

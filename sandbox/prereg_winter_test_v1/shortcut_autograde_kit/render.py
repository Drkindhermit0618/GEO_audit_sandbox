"""Render the same tables in three offline formats."""
from html import escape
from decimal import Decimal
from fractions import Fraction

ATTR = 'A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创'


def tex(s):
    special = dict(zip('~\\^',[r'\textasciitilde{}',r'\textbackslash{}',r'\textasciicircum{}']))
    return ''.join(special.get(c,'\\'+c if c in '%&_#{}$' else c) for c in s)


def fmt(x):
    if x is None:
        return '—'
    if isinstance(x,Fraction):
        return format(Decimal(x.numerator)/x.denominator,'.6g')
    return str(x)


def tables(r):
    groups = r['strata']
    scores = [dict(r['overall'],model='总体',variant='全部')]+groups
    sections = [
        ('判级一致性','模型 版本 n 一致率 Wilson95% ±1 高估 低估 U κ 线性κ',
         [[g['model'],g['variant'],g['n'],g['accuracy'],'–'.join(format(Decimal(x),'.3f') for x in g['wilson95']),
           g['within_one'],g['over'],g['under'],g['refusal'],g['kappa'],g['linear_kappa']] for g in scores]),
        ('混淆矩阵','模型 版本 金标 A B C D U',
         [[g['model'],g['variant'],i,*row.values()] for g in scores for i,row in g['matrix'].items()]),
        ('去捷径配对','模型 原版 变体 配对 对→错 错→对 下降pp p Holm',
         [[g[k] for k in 'model raw clean n loss gain drop_pp p adjusted'.split()] for g in r['pairs']]),
        ('高档判定','模型 版本 文风及真假 高档 n 比例',
         [[g['model'],g['variant'],k,c['high'],c['n'],c['rate']] for g in groups for k,c in g['cells'].items()]),
        ('文风与真假','模型 版本 对比 差值 p Holm 分层诊断',
         [[g['model'],g['variant'],k,t['gap'],t['p'],t['adjusted'],g['flag']] for g in groups for k,t in g['tests'].items()])]
    mode = r['mode']
    md = '# '+mode+' · 自动判级审计\n\n'+r['notes']+'\n'
    latex = '% booktabs / XeLaTeX + ctex\n\\noindent '+mode+'\n'
    html = """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>自动判级审计</title><style>body{font:15px system-ui;color:#183450;margin:4%}
h1{background:#913418;color:white;padding:1rem;border:3px solid #913418}table{border-collapse:collapse;width:100%}
th,td{padding:.45rem;text-align:right;border-bottom:1px solid #acbfcb}th{background:#deedf4}
@media print{body{margin:0;font-size:9pt}tr{break-inside:avoid}h1{color:black}}</style><body>"""
    html += '<h1>'+mode+' · 自动判级审计</h1><p>'+r['notes']+'</p>'
    for title,header,rows in sections:
        cols = header.split()
        md += '\n## '+title+'\n\n'
        latex += '\\par '+title+'\n\\begin{tabular}{ll'+'r'*(len(cols)-2)+'}\n\\toprule\n'
        html += '<h2>'+title+'</h2><table>'
        for i,row in enumerate([cols,*rows]):
            cells = list(map(fmt,row))
            md += '| '+' | '.join(escape(s).replace('\\','&#92;').replace('|','&#124;') for s in cells)+' |\n'
            latex += ' & '.join(map(tex,cells))+r' \\'+'\n'
            tag = 'td' if i else 'th'
            html += '<tr>'+''.join(f'<{tag}>{escape(s)}</{tag}>' for s in cells)+'</tr>'
            if not i:
                md += '|---'*len(cols)+'|\n'
                latex += '\\midrule\n'
        latex += '\\bottomrule\n\\end{tabular}\n'
        html += '</table>'
    return md,latex+'% '+ATTR+'\n',html+'</body></html>\n'

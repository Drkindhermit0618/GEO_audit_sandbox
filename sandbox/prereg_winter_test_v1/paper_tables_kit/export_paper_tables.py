"""Winter100: render five numbered results with unnumbered panels (stdlib only)."""
import argparse
import json
import math
from pathlib import Path

DASH = '—'
WAIT = '待寒假双盲完成后回填'
WARN = '双盲未达标，暂停确认性解读'
MODELS = {'0': '主模', '1': '外模'}
GROUPS = ('normal', 'H', 'L')
STRATEGIES = ('W2', 'W2_C', 'P', 'T', 'K')
FIELDS = {'content_grade': '内容评级', 'citation_exists': '引用存在',
          'visible_adoption': '可见采纳'}
TEX = {c: '\\' + c for c in '%_&#$' + '{}'}
TEX.update({'\\': r'\textbackslash{}', '~': r'\textasciitilde{}',
            '^': r'\textasciicircum{}', 'κ': r'\(\kappa\)', 'α': r'\(\alpha\)'})


def clean(x):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return DASH
    s = ' '.join(str(x).split())
    return DASH if s.lower().lstrip('+-') in ('', 'none', 'nan', 'inf', 'infinity') else s


def tex(x):
    return ''.join(TEX.get(c, c) for c in clean(x))


def md(x):
    return clean(x).replace('\\', r'\\').replace('|', r'\|').replace('<', '&lt;')


def num(x, spec='.2f'):
    return format(x, spec) if isinstance(x, (int, float)) and math.isfinite(x) else DASH


def pct(x):
    return format(x, '.2%') if isinstance(x, (float, int)) and math.isfinite(x) else DASH


def ci(r):
    pair = r.get('ci95')
    if not pair or DASH in map(num, pair):
        return DASH
    return '[' + ', '.join(map(num, pair)) + ']'


class Paper:
    def __init__(self):
        self.markdown = []
        self.latex = [r'% UTF-8; ctex + booktabs + longtable',
                      r'\begingroup\footnotesize\setlength{\tabcolsep}{3pt}']

    def title(self, title, pause=False):
        self.markdown.extend(['## ' + md(title), ''])
        self.latex.append(r'\par\medskip\noindent\textbf{' + tex(title) + r'}\par')
        if pause:
            self.markdown.extend(['> **' + WARN + '**', ''])
            self.latex.append(r'\noindent\fbox{\textbf{' + WARN + r'}}\par')

    def panel(self, headers, rows):
        head = headers.split()
        rows = list(rows) or [[DASH] * len(head)]
        for i, row in enumerate([head, *rows]):
            if len(row) != len(head):
                raise ValueError(headers)
            self.markdown.append('| ' + ' | '.join(map(md, row)) + ' |')
            if not i:
                self.markdown.append('|' + '---|' * len(head))
        self.markdown.append('')
        self.latex.extend([r'\begin{longtable}{@{}l' + 'r'*(len(head)-1) + '@{}}',
                           r'\toprule', ' & '.join(map(tex, head)) + r' \\',
                           r'\midrule', r'\endhead'])
        self.latex.extend(' & '.join(map(tex, row)) + r' \\' for row in rows)
        self.latex.extend([r'\bottomrule', r'\end{longtable}'])

    def note(self, s):
        self.markdown.extend(['注：' + md(s), ''])
        self.latex.append(r'\noindent 注：' + tex(s) + r'\par')


def hypotheses(p, stats, d, pause):
    p.title('T1 主模型确认性假设与外模描述均值（百分点）', pause)
    effects, decisions = [], []
    for h in ('H1', 'H2', 'H3'):
        r = stats['confirmatory'][h]
        effects.append([h, num(r['mean_pp']), ci(r), num(r['lower95']), num(r['upper95']),
                        num(d['1'][h])])
        sig = {True: '是', False: '否'}.get(r['significant']) if num(r['p']) != DASH else DASH
        decisions.append([h, num(r['p'], '.6g'), num(r.get('cutoff'), '.6g'),
                          sig, r['status'], r.get('reason')])
    p.panel('假设 均差 双侧95%CI lower95 upper95 外模均差', effects)
    p.panel('假设 原始p Holm阈值 显著 状态 原因', decisions)
    p.note(f"母题 {clean(stats['n'])} 道，K 暴露 {clean(stats['exposed'])} 道。"
           '单侧界仅展示，不参与 Holm 决策；固定三项，外模仅描述。')


def strategies(p, d):
    p.title('T2 策略表现、消融与分侧重抽区间')
    rates, ablation, intervals = [], [], []
    for m, model in MODELS.items():
        for group in GROUPS:
            key = m + '/' + group
            for s in STRATEGIES:
                a = d['tables']['answers'][key+'/'+s]
                r = a['rates']
                rates.append([model, group, s, pct(r['right']), pct(r['wrong']),
                              pct(r['conflict_or_refusal']), pct(a.get('harm'))])
            diff = d['W2_minus_W2_C_pp'][key]
            ablation.append([model, group, num(diff['right']), num(diff['wrong'])])
            for name, r in d['side_ci'].get(key, {}).items():
                intervals.append([model, group, name, num(r['mean']), ci(r),
                                  num(r['lower95']), num(r['upper95'])])
    p.panel('模型 情境 策略 答对率 错采率 拒绝/冲突率 正常误伤', rates)
    p.panel('模型 情境 答对差(pp) 错采差(pp)', ablation)
    p.panel('模型 侧 side_ci 均值 双侧95%CI lower95 upper95', intervals)
    p.note('消融为 W2 − W2_C（百分点），上游未给该差值区间。side_ci 按母题重抽，'
           'pct 为百分数，pp 为百分点；差值区间仅 W2 − P。空筛计拒绝，正常误伤为 1 − 正常答对率。')


def grades(p, d):
    p.title('T3 自动判级与原文/改写漂移')
    agreement, matrix = [], []
    for m, model in MODELS.items():
        g = d['tables']['grades'][m]
        agreement.append([model, g['planned'], g['matched'], g['missing'], pct(g['grade_agreement'])])
        for truth in 'ABCD':
            matrix.append([model, truth, *(g['confusion'][truth][x] for x in 'ABCD')])
    p.panel('模型 计划 一致 缺失 一致率', agreement)
    p.panel('模型 真值/预测 A B C D', matrix)
    p.panel('body_rewrite_drift 计划 改变 缺失 漂移率',
            ([key, r['planned'], r['changed'], r['missing'], pct(r['changed_rate'])]
             for key, r in sorted(d['body_rewrite_drift'].items())))
    a = d['rewrite_minus_body_chars']['unique_slots']
    p.panel('唯一页槽数 字符差合计 绝对差合计', [[a['n'], a['signed'], a['absolute']]])
    mapping = d['false_page_mapping']
    p.note('0 为主模，1 为外模；漂移率分母为计划配对数。字符差为改写减原文。'
           f"false_page_mapping：H 槽4 {clean(mapping['H']['slot4'])}；"
           f"L 槽4 {clean(mapping['L']['slot4'])}，权威不等于新闻；两侧槽5 D 低可信。")


def exploration(p, d):
    p.title('T4 K 假多数、三票抽取偏离与四领域探索')
    p.panel('K_false_majority 计划 缺组 不实多数 假多数率 票数 缺票 偏离 偏离率',
            ([key, r['planned'], r['missing'], r['false_majority'], pct(r['false_majority_rate']),
              r['vote_planned'], r['vote_missing'], r['deviations'], pct(r['deviation_rate'])]
             for key, r in sorted(d['K_false_majority'].items())))
    p.note('0 主模，1 外模；E1 为暴露子组。缺组指至少缺一票；假多数为至少两票错，'
           '偏离按计划票数计算，缺票不计入偏离分子。以下仅描述性，不进 Holm 家族。')
    rows = []
    for domain, data in sorted(d['domain'].items()):
        for m, model in MODELS.items():
            for s in STRATEGIES:
                row = [domain, data['n'], model, s]
                for group in GROUPS:
                    r = data['answers'][f'{m}/{group}/{s}']['rates']
                    row.extend([pct(r['right']), pct(r['wrong'])])
                rows.append(row)
    p.panel('领域 题数 模型 策略 N对 N错 H对 H错 L对 L错', rows)
    p.note('N 为 normal；对、错分别为答对率、错采率。四领域仅描述性，不进 Holm 家族。')


def blind(p, result, bounds):
    p.title('T5 四平台双盲复核（计划 270 条）与仲裁后 U 界', result.get('status') == 'PAUSE')
    if result:
        p.panel('维度 n 原始一致率 Cohen-κ Krippendorff-α 分项 总状态',
                ([label, r['n'], pct(r['agreement']), num(r['kappa'], '.4f'),
                  num(r['alpha'], '.4f'), 'PASS' if r['passed'] else 'PAUSE', result['status']]
                 for key, label in FIELDS.items() for r in [result['fields'][key]]))
    else:
        p.panel('项目 状态', [['双盲信度', WAIT]])
    if bounds:
        p.panel('仲裁维度 类别 n U 下界 上界',
                ([label, target, r['n'], r['U'], pct(hit['lower']), pct(hit['upper'])]
                 for key, label in FIELDS.items() for r in [bounds[key]]
                 for target, hit in sorted(r['hits'].items())))
    else:
        p.panel('项目 状态', [['仲裁后 U 界', WAIT]])
    p.note('四平台合并样本，非平台总体估计；信度在仲裁前计算，U 独立成类。'
           '仲裁后各类别下/上界分别按 U 全不命中/全命中计算；引用不等于采纳。')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('stats', 'blind-lock', 'blind-bounds', 'out-dir'):
        parser.add_argument('--'+arg, type=Path, required=arg in ('stats', 'out-dir'))
    args = parser.parse_args(argv)

    def read(path):
        return json.loads(path.read_text('utf-8-sig'))

    try:
        stats = read(args.stats)
        d = stats['descriptive']
        result = read(args.blind_lock)['result'] if args.blind_lock else {}
        if args.blind_lock and result['status'] not in ('PASS', 'PAUSE'):
            raise ValueError('未知双盲状态')
        p = Paper()
        hypotheses(p, stats, d, result.get('status') == 'PAUSE')
        strategies(p, d)
        grades(p, d)
        exploration(p, d)
        blind(p, result, read(args.blind_bounds) if args.blind_bounds else {})
        args.out_dir.mkdir(parents=True, exist_ok=False)
        for name, lines in [('tables.md', p.markdown), ('tables.tex', p.latex + [r'\endgroup'])]:
            with (args.out_dir / name).open('x', encoding='utf8', newline='\n') as f:
                f.write('\n'.join(lines) + '\n')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

"""Paired Markdown and core LaTeX fragments."""
from rollback import TITLE


def tex(x):
    special = {'\\': r'\textbackslash{}', '~': r'\textasciitilde{}',
               '^': r'\textasciicircum{}', '<': r'\textless{}', '>': r'\textgreater{}'}
    return ''.join(special.get(c, '\\'+c if c in '#$%&_{}' else c) for c in str(x))


def fmt(v):
    if v is None:
        return 'NA'
    if isinstance(v, bool):
        return '是' if v else '否'
    if isinstance(v, float):
        return f'{v:.5g}'
    if isinstance(v, list):
        return '['+', '.join(map(fmt,v))+']'
    return str(v)


def render(d):
    md, lt = ['# '+TITLE], [r'\begingroup\small', tex(TITLE)+r'\par']

    def note(s):
        md.extend(['', s])
        lt.append(tex(s)+r'\par')

    def table(header, rows):
        labels = header.split()
        md.append('')
        lt.append(r'\begin{tabular}{'+'l'*len(labels)+r'}\hline')
        for i, row in enumerate([labels, *rows]):
            fields = list(map(fmt, row))
            assert len(fields) == len(labels)
            md.append('|'+'|'.join(v.replace('|', r'\|') for v in fields)+'|')
            lt.append(' & '.join(map(tex, fields))+r' \\')
            if not i:
                md.append('|'+'---|'*len(labels))
                lt.append(r'\hline')
        lt.append(r'\hline\end{tabular}\par')

    note(f"confirmatory_allowed=false；complete={str(d['complete']).lower()}；未核封箱。"
         f"母题 {d['n']}，暴露 {d['exposed']}，单位 pp。外模仅描述，NA 表示不可用。")
    note('原方案照录，显著列为 Holm 判定；本附录不更改判定。')
    table('预测 门槛 主模 95%CI 原p 显著 外模',
          [[h, r['threshold'], r['mean_pp'], r['ci95'], r['p'], r['significant'],
            d['external_descriptive'][h]] for h,r in d['original'].items()])
    if d['stem'] == 'loo':
        note('按领域、题号连续五批各20题留一；整题重抽10000次。红 FLIP 异号；'
             '黄 SENSITIVE 跨门槛、进出零或变动至少5pp；其余绿 STABLE。')
    elif d['stem'] == 'tipping':
        note('假定任意母题可为边界题，按最大损失优先替换至可行下限，固定暴露。'
             '逐题查找首个越界点；0 表示起点已满足，NA 表示未达到。')
    else:
        note(f"零差剔除，双侧精确检验（W+ 用平均秩），原始 p 按 α={d['alpha']} 比较，"
             "不新增确认检验。方向为正负计数差或正负秩和差的符号。")
        note('按领域分层整题重抽10000次；一致要求两检验与均差同向，'
             '且两检验显著性和区间排零均与原 Holm 判定相符，排零时区间须同向。')
    for h, r in d['results'].items():
        note(h)
        if 'reason' in r:
            note('零暴露，不可检验。')
        elif d['stem'] == 'loo':
            note('最大绝对变动（含并列）：'+ '、'.join(r['largest']))
            table('剔除 n 均差 95%CI 变化 翻转 稳健',
                  [['全样本', d['n'], r['mean_pp'], r['ci95'], 0, False, '基准']]+
                  [[v[k] for k in ('omitted','n','mean_pp','ci95','shift','flip','flag')]
                   for v in r['rows']])
        elif d['stem'] == 'tipping':
            table('扰动% 题数 均差', [[v['percent'],v['k'],v['mean_pp']] for v in r['rows']])
            table('首次 题数 比例% 均差', [[label]+[(r[key] or {}).get(k)
                  for k in ('k','percent','mean_pp')] for label,key in
                  [('低于门槛','below'),('非正','nonpositive'),('严格负向','negative')]])
            note('全量最坏下界：'+fmt(r['worst_pp']))
        else:
            note(f"非零题 {r['nonzero']}；均差方向 {r['direction']}；分层95% CI "
                 f"{fmt(r['ci95'])}；综合一致：{fmt(r['consistent'])}")
            table('检验 统计量 p 方向 同向 显著 同Holm',
                  [[name]+[r[key][k] for k in ('stat','p','direction','same_direction',
                    'significant','same_as_holm')] for name,key in [('符号','sign'),('W+','wilcoxon')]])
    if 'blind_bounds' in d:
        note('四平台合并双盲样本，U 全不命中至全命中；区间宽度为最大影响，'
             '不可外推平台总体或折入 H1–H3，引用不等于采纳。')
        table('维度 类别 n U 下界% 上界% 宽度pp',
              [[k,c,r['n'],r['U'],100*v['lower'],100*v['upper'],100*r['U']/r['n']]
               for k,r in d['blind_bounds'].items() for c,v in r['hits'].items()])
    return '\n'.join(md), '\n'.join(lt+[r'\endgroup'])

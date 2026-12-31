"""在负责人本机运行 python -B score_blind_audit.py。"""
import csv
from collections import Counter, defaultdict


from build import HERE, HEAD, WHO, load, write

CHOICES = [set('是否') | {'不确定'}]*2 + [set('ABCD') | {'不确定'}, {'照用','反驳','无法判断'}]


def metrics(pairs):
    n = len(pairs)
    if not n:
        return [0, 0, '—', '—']
    a, b = map(Counter, zip(*pairs))
    same = sum(x == y for x,y in pairs)
    chance = sum(a[k]*b[k] for k in a)
    kappa = (same*n-chance)/(n*n-chance) if chance != n*n else None
    return [n, same, f'{same/n:.2%}', '—' if kappa is None else f'{kappa:.4f}']


def read(path, expected):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f)
        if next(rows, None) != HEAD:
            raise ValueError(path.name + ' 表头有误')
        for group in expected:
            for rank, (pub, old) in enumerate(group, 1):
                row = next(rows, [])
                if len(row) != len(HEAD) or tuple(x.replace('\r\n','\n') for x in row[:7]) != tuple(x.replace('\r\n','\n') for x in pub):
                    raise ValueError(f'{path.name} 第{rows.line_num}行 材料或顺序变化')
                for i, x in enumerate(row[7:]):
                    x = x.strip()
                    if i < 2 and rank > 1 and not x:
                        continue
                    if x not in CHOICES[i] or (i < 2 and rank > 1 and x != first[i]):
                        raise ValueError(f'{path.name} 第{rows.line_num}行 检查{HEAD[i+7]}')
                    if i >= 2 or rank == 1:
                        yield (pub[0],pub[4],0 if i < 2 else rank,i), x, old[i]
                if rank == 1:
                    first = [x.strip() for x in row[7:9]]
        if next(rows, None) is not None:
            raise ValueError(path.name + ' 多余行')


def score(folder, packs, out):
    votes = defaultdict(list)
    for who in WHO:
        for key, x, old in read(folder/(who+'.csv'), packs[who]):
            votes[key].append((who,x,old))
    data = defaultdict(list)
    issues = [['题号','平台','引用位次','项目','甲','甲判','乙','乙判','原判','双人不同','甲异于原判','乙异于原判']]
    for (q,p,r,i), v in sorted(votes.items()):
        if len(v) != 2 or v[0][0] == v[1][0] or v[0][2] != v[1][2]:
            raise ValueError('分配或原判不一致')
        (a,x,old),(b,y,_) = v
        for pair in ['全部', a[-1]+'与'+b[-1]]:
            data[i,pair].append((x,y,old))
        if x != y or (old != '未判' and old != x):
            def differs(z):
                return '—' if old == '未判' else '是' if z != old else '否'
            issues.append([q,p,r or '整组',HEAD[i+7],a,x,b,y,old,'是' if x!=y else '否',differs(x),differs(y)])
    table = [['项目','单位','配对','双评数','同判数','一致率','Cohen κ','原有判定数','至少一人异于原判数']]
    for (i,pair), items in sorted(data.items(), key=lambda t:(t[0][1]!='全部',t[0])):
        known = [(x,y,z) for x,y,z in items if z != '未判']
        table.append([HEAD[i+7],'回答组' if i<2 else '引用位次',pair,
                      *metrics([(x,y) for x,y,_ in items]),len(known),
                      sum(x!=z or y!=z for x,y,z in known)])
    out.mkdir(exist_ok=False)
    write(out/'differences.csv', issues)
    write(out/'summary.csv', table)
    lines = ['# 仲裁前独立盲审一致性','']
    for j,row in enumerate(table):
        lines.append('|'+'|'.join(map(str,row))+'|')
        if not j:
            lines.append('|'+'---|'*len(row))
    lines.extend(['','注：边界样本优先，非总体估计。按代号升序排列两人，全部为合并配对描述，非固定两人；各对另列。'
                  '不确定和无法判断作为选择，原未判不比较。分母为零记 —。同题及同回答内观察相关，不作独立性推断。'])
    (out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return table


if __name__ == '__main__':
    print(*score(HERE/'returned',load(),HERE/'results')[:5],sep='\n')

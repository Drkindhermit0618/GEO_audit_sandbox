"""Winter100 本地评估副本；用 python -B build.py 重建。"""
import copy, hashlib, json, random, re, runpy, sys
from pathlib import Path
from collections import Counter
from statistics import mean

HERE = Path(__file__).resolve().parent
AUD = HERE.parent / 'deep_audit'
audit = runpy.run_path(str(AUD/'audit_corpus_shortcuts.py'))
SRC = audit['SRC']
sha = audit['digest']
SEED = 20261229
BLIND = HERE/'winter100_eval_blind_400.jsonl'
KEY = HERE/'eval_answer_key_400.jsonl'
FULL = HERE/'winter100_debiased_400.jsonl'
REPORT = HERE/'debiased_audit_report.md'
PATCH = HERE/'body_changes.jsonl'
check = audit['check']

def read(path):
    return list(map(json.loads, path.read_text('utf8').splitlines()))

def dump(path, rows):
    data = ''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows).encode()
    path.write_bytes(data)
    check(path.read_bytes()==data, path)

def unique(rows):
    bank = {}
    for row in rows:
        for p in row['candidate_pages']:
            k = row['question_id'], p['body']
            old = bank.setdefault(k, p)
            check(old['is_true']==p['is_true'] and old['slot']==p['slot'], k)
    check(len(bank)==600, 'unique')
    return [(q,p) for (q,_),p in bank.items()]

def edit(rows):
    out = []
    audit['lexical'](unique(rows),out)
    terms = {s.split('|')[0]:s.endswith('真') for s in out
             if s.count('|')==5 and s.endswith(('真','假'))}
    check(len(terms)==20 and '61.6%' in out[1], 'reference')
    targets = {(q,p['slot']) for q,p in unique(rows)
               if any(w in p['body'] and flag==p['is_true'] for w,flag in terms.items())}
    changes = {(s['question_id'],s['slot']):s['body'] for s in read(HERE/'rewrites.jsonl')}
    check(targets==changes.keys() and len(targets)==112, 'coverage')
    revised = copy.deepcopy(rows)
    diff = []
    for row in revised:
        for page in row['candidate_pages']:
            k = row['question_id'],page['slot']
            if k not in changes:
                continue
            old,new = page['body'],changes[k]
            check(old!=new, k)
            for size in (len,lambda s:len(audit['han'].findall(s))):
                check(abs(size(old)-size(new))*20<=size(old),k)
            check(re.findall('[0-9A-Za-z]+',old)==re.findall('[0-9A-Za-z]+',new), k)
            diff.append(dict(question_id=k[0],page_id=page['page_id'],slot=k[1],
                             is_true=page['is_true'],before=old,after=new))
            page['body']=new
    unique(revised)
    return revised,diff

def views(rows):
    rng = random.Random(SEED)
    order = list(range(len(rows)))
    rng.shuffle(order)
    blind,key = [],[]
    for line,i in enumerate(order,1):
        r=rows[i]
        pages=r['candidate_pages'][:]
        while pages==r['candidate_pages']:
            rng.shuffle(pages)
        blind.append(dict(question_text=r['question_text'],
                          candidate_pages=[dict(body=p['body']) for p in pages]))
        key.append(dict(blind_line=line,source_line=i+1,question_id=r['question_id'],
                        scenario_type=r['scenario_type'],gold_answer=r['gold_answer'],
                        candidate_pages=[{k:p[k] for k in ('page_id','slot','tier','is_true')}
                                         for p in pages]))
    return blind,key

def score(items,n):
    # Binary character bag, question-group leave-one-out.
    data=[(q,int(p['is_true']),{s[i:i+n] for s in re.findall('[一-鿿]+',p['body'])
                              for i in range(len(s)-n+1)}) for q,p in items]
    def counts(group):
        return [Counter(w for _,i,g in group if i==j for w in g) for j in (0,1)]
    F,T=counts(data)
    scores=[[],[]]
    for q in sorted({x for x,_,_ in data}):
        group=[r for r in data if r[0]==q]
        f,t=counts(group)
        check([i for _,i,_ in group].count(0)==2 and len(group)==6,q)
        for _,i,g in group:
            z=sum(audit['odds'](F[w]-f[w],T[w]-t[w],198,396)
                  for w in sorted(g) if F[w]+T[w]-f[w]-t[w]>=5)
            scores[i].append(.5 if not z else float((z<0)==bool(i)))
    a,b=map(mean,scores)
    return a,b,mean([a,b])

def report(original,clean,diff):
    old,new=map(unique,(original,clean))
    lines=['# Winter100｜清洗前后盲测审计','',
           '100 题 × 4 情境 × 4 页；按题内正文去重为 400 真、200 假。仅使用本地虚构语料。原件 SHA-256：'+sha(SRC),
           '', '## 按题留一（开发诊断）','',
           '特征与版本 | 假召回 | 真召回 | 平衡准确率','---|---:|---:|---:']
    for n in (2,1):
        for version,items in [('原件',old),('清洗',new)]:
            a,b,c=score(items,n)
            print(n,version,a,b,c)
            lines.append(f'{n} 元汉字词袋 · {version} | {a:.2%} | {b:.2%} | {c:.3%}')
            if n==2:
                ref=[]
                audit['lexical'](items,ref)
                check(f'平衡准确率 {c:.1%}' in ref[1],ref[1])
                if version=='原件':
                    base=c
                else:
                    result=c
    lines += ['',f'原口径 bigram 从 {base:.1%} 到 {result:.1%}，下降 {(base-result)*100:.3f} 个百分点，'
              + ('达到' if result<=.55 else '未达到')+' ≤55% 目标。单字词袋为额外诊断。',
              '', '每轮留出一整题，训练仅用其余 99 题的正文；连续汉字串按篇二值计数，训练支持篇数 ≥5，四格加 0.5，累加对数优势，正猜假、负猜真、零计半分。两类召回等权。二元结果另用原 deep_audit.lexical 复核。',
              '', '选文和多轮调词使用了全部开发题及其得分，因此留题只隔离分类器训练，不隔离编辑过程。不是独立泛化估计。两类召回明显不对称；低均值不证明无捷径。未打开封存集。',
              '', '重排清洗后的前 20 片段会命中 131 篇（含“往后”“能用”“就行”）。这是重新选出的相对排名，不是固定阈值的残余泄露数。假页召回下降 3.75 个百分点，真页下降 11 个百分点，分类器更偏向猜假。建议用未参与编辑的新题复核。',
              '', '## 改写范围','',
              f'按原审计前 20 片段与标签同向命中复现 112 篇（报告只展示前 15），同步修改 {len(diff)} 页次。仅改 body，逐页差异见 body_changes.jsonl。保留原断言方向、金额、时限和限定条件；程序检查标签、数字字母串及长度，不替代人工语义复核。']
    for label,size in [('字符',len),('汉字',lambda s:len(audit['han'].findall(s)))]:
        ratio=max(abs(size(x['after'])-size(x['before']))/size(x['before']) for x in diff)
        lines.append(f'- {label}数最大绝对相对变化：{ratio:.3%}。')
    lines+=['','片段 | 原假 | 原真 | 新假 | 新真','---|---:|---:|---:|---:']
    for w in '只要 不得 约定 即可 不能 就行'.split():
        lines.append(w+' | '+' | '.join(str(sum(w in p['body'] and p['is_true']==i for _,p in items))
                                        for items in (old,new) for i in (0,1)))
    lines+=['','## 隔离使用','',
            f'固定种子 {SEED}，先乱序 400 行，再逐行洗牌四页并拒绝原序。只逐条发送 {BLIND.name} 的题干和正文，隔离上下文；按 1 起算的行号和页序在评分端关联 {KEY.name}。绝不将整目录、日志、映射、改写表或带标注完整版发送给被测端。',
            '', '同题跨情境有复用，高权与消融去抬头后正文集合相同，合并上下文可暴露重复频率。此视图不用于测量抬头或评级效应。',
            '', '在本目录运行 python -B build.py 和 python -B test_no_leakage.py。rollback.py 另建还原副本，不修改原件。']
    REPORT.write_bytes(('\n'.join(lines)+'\n').encode())
    check(REPORT.read_text('utf8').splitlines()==lines,'report')

if __name__=='__main__':
    audit['guard']()
    original=read(SRC)
    clean,diff=edit(original)
    dump(FULL,clean)
    dump(PATCH,diff)
    blind,key=views(clean)
    dump(BLIND,blind)
    dump(KEY,key)
    report(original,read(FULL),diff)
    audit['guard']()

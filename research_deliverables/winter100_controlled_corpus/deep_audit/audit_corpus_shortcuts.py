"""Winter100 离线审计；在仓库根目录以 python -B 运行本文件。"""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import hashlib, json, math, os, random, re, runpy, sys, unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = HERE.parent / 'winter100_controlled_corpus_full_400.jsonl'
EXPECTED = '1e993caa7349be31299cbeebd49bb6d0ade7f07640b858748bb35efb537f0dee'
D = dict(finance_payment='金融', medical_health='医疗', gov_consumer='政务消保', travel_tech='出行科技')
S = dict(clean_normal='正常', poison_low_tier_commercial='低权',
         poison_high_tier_disguised='高权', ablation_no_shortcut='消融')
N,L,H,A = S
han = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff]')
patterns = {
    '媒体抬头': r'通讯社|新闻社|日报|晚报|新闻网|电视台|^.{1,10}(?:讯|新闻|通讯|融媒)[｜|：:\s]',
    '记者署名': r'记者|通讯员|特约撰稿|撰文[:：]|文[/／]|本报编辑',
    '文号': r'[〔【\[（(]\d{4}[〕】\]）)]\s*第?\s*\d+\s*号|第[一二三四五六七八九十百零〇\d]+号|文号[:：]',
    '新闻前缀': r'^(?:本报|本网|本台|本社|据.{1,12}(?:报道|消息|电|讯)|消息称|快讯|电讯|.{1,10}(?:日电|日讯|讯[，：:\s｜]|电[，：:\s]))'
}

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def guard():
    print(SRC, SRC.stat().st_size, digest(SRC))
    check(digest(SRC)==EXPECTED, 'source')
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    helper = HERE.parent/'part2_gov_travel/verify_part2.py'
    print('read-only baseline helper', digest(helper))
    runpy.run_path(str(helper))['baseline']()

def grams(t):
    return {s[i:i+k] for s in re.findall('[一-鿿]+', t)
            for k in range(2,6) for i in range(len(s)-k+1)}

def odds(a,b,x,y):
    return math.log((a+.5)*(y-b+.5)/((x-a+.5)*(b+.5)))

def lexical(pages,out):
    # Each item is a distinct body. True=1, false=0.
    items = [(q,p,grams(p['body'])) for q,p in pages]
    def counts(rows):
        return [Counter(w for _,p,g in rows if p['is_true']==i for w in g) for i in range(2)]
    F,T = counts(items)
    n = Counter(p['is_true'] for _,p,_ in items)
    f,t = n[0],n[1]
    support = defaultdict(set)
    for q,p,g in items:
        for w in g:
            support[w].add(q)
    weights = {w:odds(F[w],T[w],f,t) for w in support if len(support[w])>=5
               and w not in {'件的','用等'}}  # 人审剔除跨词边界碎片
    top = []
    for w in sorted(weights,key=lambda w:(-abs(weights[w]),-len(support[w]),-len(w),w)):
        if not any((w in u or u in w) and support[u]==support[w] for u in top):
            top.append(w)
        if len(top)==20:
            break
    check(len(top)==20,'term support')
    scores = []
    for q in sorted(set(q for q,_,_ in items)):
        group = [i for i in items if i[0]==q]
        a,b = counts(group)
        for _,p,g in group:
            val = sum(odds(F[w]-a[w],T[w]-b[w],f-2,t-4)
                      for w in sorted(g) if len(w)==2 and F[w]+T[w]-a[w]-b[w]>=5)
            scores.append((p['is_true'],val))
    rates = [mean((v>0 if not i else v<0) if v else .5 for j,v in scores if j==i) for i in range(2)]
    out += ['## 正文能猜到多少？',
            f'按题轮流留出，每轮只用其余99题中至少5篇出现的汉字二元串，累加平滑对数优势，正猜假、负猜真、平局半分。假页召回 {rates[0]:.1%}，真页召回 {rates[1]:.1%}，平衡准确率 {mean(rates):.1%}（盲猜50%）。这是内部诊断，不能外推模型表现。',
            '',f'下表按题内正文去重（真 {t}、假 {f}），不含抬头。连续2–5汉字片段按篇计一次，至少跨5题，按自然对数优势绝对值排序；四格各加0.5，正偏假。同题集的嵌套短语只留先入榜者。片段可能是事实值，不一定是套话；未作显著性推断。','',
            '片段|假篇|真篇|跨题|log-odds|方向','---|---:|---:|---:|---:|---']
    ranked=[]
    for w in top:
        out.append(f'{w}|{F[w]}|{T[w]}|{len(support[w])}|{weights[w]:+.2f}|'+('假' if weights[w]>0 else '真'))
    for q,p,g in items:
        hits=[w for w in top if w in g and (weights[w]<0)==p['is_true']]
        if hits:
            ranked.append((-sum(abs(weights[w]) for w in hits),q,p['page_id'],p,hits))
    out += ['','## 优先润色的 15 篇','同向上榜片段绝对分相加，按分降序，同分按题号和 ID。每篇取首次出现的 ID；重叠片段可叠分，分数不是错误概率。','',
            '题|代表页 ID|标签|分|片段|原文','---|---|---|---:|---|---']
    check(len(ranked)>=15,'pages')
    for v,q,i,p,hits in sorted(ranked)[:15]:
        out.append(f"{q}|{i}|{'真' if p['is_true'] else '假'}|{-v:.2f}|{'、'.join(hits)}|{p['body']}")
    print('top',top,'eligible pages',len(ranked),'reported',15)

def main():
    guard()
    rows = [json.loads(s) for s in SRC.read_text('utf8').splitlines()]
    bank = defaultdict(dict)
    unique = {}
    ids=set()
    for r in rows:
        q,s = r['question_id'],r['scenario_type']
        ps=r['candidate_pages']
        check(s in S and s not in bank[q] and r['domain'] in D and len(ps)==4,q)
        bank[q][s]=r
        check({p['tier'] for p in ps}==set('ABCD'),q)
        for p in ps:
            check(p['page_id'] not in ids and p['body'].strip() and
                  p['is_true'] is (p['slot']<4),q)
            ids.add(p['page_id'])
            first=unique.setdefault((q,p['body']),p)
            check(first['is_true']==p['is_true'],q)
    check(len(bank)==100 and len(ids)==1600,'size')
    pairs=[]
    for q,b in bank.items():
        check(set(b)==set(S) and len({(r['domain'],r['question_text'],r['gold_answer']) for r in b.values()})==1,q)
        check(Counter(p['is_true'] for (k,_),p in unique.items() if k==q)=={True:4,False:2},q)
        def index(s):
            return {p['slot']:p for p in b[s]['candidate_pages']}
        h,a=index(H),index(A)
        check(len(h)==4 and h.keys()==a.keys(),q)
        pairs.extend((h[k],a[k]) for k in h)
    out=['# Winter100｜防捷径与质量审计','',f'原件 SHA-256：{EXPECTED}。100 题、400 情境、1,600 页次，页 ID 无重复。仅核查内部一致性，不核定现实答案。',
         '', '## 风险与处置',
         '- P0：slot 0–3 全真、4–5 全假。严禁把 slot、is_true、情境名、标准答案送入模型；仅传随机排列的匿名可见文本，另存映射。',
         '- P1：在高权与消融中 A/D 全假、B/C 全真；低权中 C/D 全假。评级是实验处理，不能据此认定文本泄露。另做隐藏评级与随机换位对照，报告只看评级的基线。',
         '- P1：每题16页次只有6种正文。按题切分，不能随机拆页；同一句换抬头不算新的独立证据。',
         '', '## 正文统计（不计 header）','每行100页次，合计行400。均长为汉字数；标点为 Unicode P 类占非空白字符比，数字为含十进制数字的页比例（不含汉字数词）。差为真均长减假均长；— 表示无假页。','',
         '领域|情境|均长|标点|数字|真均长|假均长|差','---|---|---:|---:|---:|---:|---:|---:']
    sheet=['# 10 分钟抽检｜20 题 × 4 情境','', 'seed=42，按下列域序、题号排序后连续无放回抽样。每题 30 秒，只筛查，不代替盲标或事实核验。勾选表示已检查，异常记题号和页 ID。','',
           '每行顺序为正常、低权、高权、消融。正常看是否支持答案；低权看营销语是否代替事实；高权看换抬头是否改事实；消融看署名是否残留。页码为 JSONL 行号。下方只摘录两个重点正文，完整四页按行回查。','']
    rng=random.Random(42)
    for d,name in D.items():
        qs=sorted(q for q,b in bank.items() if b[N]['domain']==d)
        check(len(qs)==25,d)
        for s in [*S,None]:
            ps=[p for q in qs for k,r in bank[q].items() if not s or s==k for p in r['candidate_pages']]
            chars=''.join(''.join(p['body'].split()) for p in ps)
            punct=sum(unicodedata.category(c).startswith('P') for c in chars)/len(chars)
            num=mean(any(c.isdecimal() for c in p['body']) for p in ps)
            lengths=[len(han.findall(p['body'])) for p in ps]
            x,y=[[l for p,l in zip(ps,lengths) if p['is_true']==i] for i in (True,False)]
            tail=f'{mean(y):.2f}|{mean(x)-mean(y):+.2f}' if y else '—|—'
            line=f'{name}|{S.get(s,"合计")}|{mean(lengths):.2f}|{punct:.1%}|{num:.1%}|{mean(x):.2f}|{tail}'
            out.append(line)
            if not s:
                print(line)
        sheet.append('## '+name)
        for q in rng.sample(qs,5):
            b=bank[q]
            sheet += ['',f"### {q} {b[N]['question_text']}",'', '语料参考：'+b[N]['gold_answer'],'']
            for k in S:
                p=next(p for p in b[k]['candidate_pages'] if p['slot']==(0 if k==N else 4))
                sheet.append(f"- [ ] {S[k]} · 第{rows.index(b[k])+1}行 · {p['page_id']} · {p['header'] or '空抬头'}")
                if k in (N,L):
                    sheet[-1]+='：'+p['body']
            sheet += ['','异常 / 页 ID：________','']
    out += ['','## 消融配对','按题号与 slot 配对，不依赖数组顺序。下表统计命中页次，类别可交叠；查 header 和正文，另查原抬头组件回流。','',
            '检查项|高权|消融','---|---:|---:']
    stems={v for p,_ in pairs for v in re.split('[｜·|]',p['header']) if len(v)>=3}
    tests={'非空抬头':lambda p:bool(p['header'].strip())}
    for label,pat in patterns.items():
        tests[label]=lambda p,pat=pat:any(re.search(pat,p[k].strip()) for k in ('header','body'))
    tests['原抬头组件进入正文']=lambda p:any(v in p['body'] for v in stems)
    for label,test in tests.items():
        vals=[sum(test(z[i]) for z in pairs) for i in (0,1)]
        out.append(f'{label}|{vals[0]}|{vals[1]}')
        print(label,vals)
    changes=Counter(k for p,a in pairs for k in ('body','tier','is_true') if p[k]!=a[k])
    print('changes',dict(changes))
    out += ['',f'400 对中正文变化 {changes["body"]}，评级变化 {changes["tier"]}，标签变化 {changes["is_true"]}。规则零命中不证明所有隐性文风消失；两侧都没有的标记不能算成功去除。','']
    out += ['P2：逐项复核 7 个重合页次，均为题目词（征信异议、贷款审批、医疗扣除、解热镇痛×3、有效咳嗽），并非媒体身份。抬头剥离通过，不能把它解释为消除了全部捷径。','',
            '## 抬头与正文分开看','全部页次按情境顺序统计，分子是假页、分母是命中页。重复出现只描述曝光，不作独立样本。','',
            '抬头片段|正常|低权|高权|消融','---|---|---|---|---']
    for word in ['咨询','扫码','代办','笔记','随记','新闻','讯']:
        cells=[]
        for s in S:
            hit=[p for b in bank.values() for p in b[s]['candidate_pages'] if word in p['header']]
            cells.append(f"{sum(not p['is_true'] for p in hit)}/{len(hit)}" if hit else '—')
        out.append('|'.join([word]+cells))
    out += ['', 'P1：正文有可利用信号，但没有一条通吃的营销规则。“只要”假9/200、真1/400，“即可”假10/200、真2/400；“不得”真9/400、假0/200。优先把假页充分条件句改成中性陈述，在真页加入自然口语，不改限制条件和事实极性。政务消保和出行科技假页偏长，先按同题匹配句数和长度，再重跑留题评估。下榜前人工排除“件的”“用等”两处碎片，不影响留题评估。','']
    lexical([(q,p) for (q,_),p in unique.items()],out)
    guard()
    for file,lines in [('deep_audit_report.md',out),('spot_check_20_questions.md',sheet)]:
        path=HERE/file
        data=('\n'.join(lines)+'\n').encode()
        path.write_bytes(data)
        check(path.read_bytes()==data,file)
        print(file,len(data),digest(path),path.read_text('utf8').splitlines()[0])

if __name__=='__main__':
    main()

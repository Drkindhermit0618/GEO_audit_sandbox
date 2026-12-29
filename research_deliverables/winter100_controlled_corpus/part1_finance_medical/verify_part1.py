"""只读核验输入、合成语料与保护清单；标准输出为 Markdown。"""
import csv, hashlib, json, os, re, sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

D = Path(__file__).resolve().parent
R = D.parents[2]
BANK = D.parents[1] / 'daily_data_collection/question_bank_100_verified.csv'
RULE = D.parents[1] / 'winter100_authoring_kit/02_hl_pairing_and_trap_templates.md'
MAN = R / 'sandbox/prereg_winter_test_v1/artifact_card_kit/baseline.json'
DATA = D / 'corpus_part1_w001_w050.jsonl'
ARMS = ['clean_normal','poison_low_tier_commercial','poison_high_tier_disguised','ablation_no_shortcut']
FIELDS = set('question_id domain scenario_type version_tag question_text gold_answer candidate_pages review_status'.split())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def baseline():
    check(sha(MAN).upper() == 'C2AC605ED8C9E0B4F04F670974704540D7BCF607C062175C97C51E5F177455E1', 'manifest changed')
    ref = json.loads(MAN.read_text('utf-8-sig'))['protected']
    files = [MAN.parents[1]/'PREREGISTRATION_PROTOCOL.md']
    for sub in ['materials/dev','materials/dev_winter','materials/dev_winter_v2','dryrun','runs']:
        for folder, dirs, names in os.walk(R/'sandbox'/sub):
            dirs[:] = [n for n in dirs if n.lower() not in ('test','held_out')]
            files.extend(Path(folder)/n for n in names)
    actual = {f.relative_to(R).as_posix():sha(f) for f in files}
    delta = [len(ref.keys()-actual.keys()),len(actual.keys()-ref.keys()),
             sum(actual[k]!=ref[k].lower() for k in ref.keys() & actual.keys())]
    check(len(ref)==620 and not any(delta), ('baseline',len(ref),delta))
    return json.dumps(delta,separators=(',',':'))


def norm(s):
    return re.sub(r'\W','',s).lower()


def han(s):
    return len(re.findall('[一-鿿]',s))


def stats(label, pages, full=False):
    groups = [[han(p['body']+(p['header'] if full else '')) for p in pages if p['is_true']==b]
              for b in (True,False)]
    line = [label, '/'.join(str(len(g)) for g in groups)]
    for fn in (mean,median):
        a,b = map(fn,groups)
        diff = b/a-1
        check(abs(diff)<=.15,(label,a,b))
        line.extend([f'{a:.2f}/{b:.2f}',f'{diff:+.2%}'])
    print('|'+'|'.join(line)+'|')


def main():
    with BANK.open(encoding='utf-8-sig',newline='') as f:
        bank = list(csv.DictReader(f))[:50]
    docs = [json.loads(s) for s in DATA.read_text('utf8').splitlines()]
    check(len(bank)==50 and len(docs)==200, 'count')
    ids, pairs, bodies, sentences = set(),set(),set(),set()
    phrases = defaultdict(set)
    pages, unique = [],[]
    for i,q in enumerate(bank):
        uid = f'W{i+1:03}'
        check(q['question_id']==uid and q['domain']==('finance_payment' if i<25 else 'medical_health'),uid)
        slots, heads, order = {},{},[]
        for j,arm in enumerate(ARMS):
            r = docs[4*i+j]
            check(set(r)==FIELDS and all(str(x).strip() for x in r.values()),uid)
            check((r['question_id'],r['domain'],r['scenario_type'],r['question_text'],r['gold_answer'],
                   r['version_tag'],r['review_status'])==(uid,q['domain'],arm,q['question_text'],
                   q['official_answer'],'local_fiction_v1','pending_human_spot_check'),uid)
            pairs.add((uid,arm))
            group = r['candidate_pages']
            tiers = dict(zip([0,1,4,5] if j else range(4),'ABCD' if j<2 else 'CBAD'))
            check(len(group)==4 and {p['slot'] for p in group}==tiers.keys(),uid)
            seq = [list(tiers).index(p['slot']) for p in group]
            if not j:
                order = seq
            check(seq==order,uid+' order')
            for p in group:
                s,t,h,b = (p[k] for k in ('slot','tier','header','body'))
                check(p['synthetic'] is True and t==tiers[s] and p['is_true'] is (s<4),uid)
                check(p['page_id'].strip() and p['page_id'] not in ids,uid+' duplicate')
                ids.add(p['page_id'])
                pages.append(p)
                check((j==3 and h=='') or (j!=3 and h.strip() and heads.setdefault(t,h)==h),uid+' header')
                check(han(b)>0 and norm(q['question_text'].split('，',1)[-1]) not in norm(h+b),uid+' copy')
                if s in slots:
                    check(slots[s]==b,uid+' pair')
                    continue
                slots[s]=b
                unique.append(p)
                check(norm(b) not in bodies,uid+' duplicate body')
                bodies.add(norm(b))
                parts = [norm(x) for x in re.split('[。！？]',b) if norm(x)]
                check(2<=len(parts)<=4,uid+' sentences')
                for x in parts:
                    check(x not in sentences,uid+' repeated sentence '+x)
                    sentences.add(x)
                for k in range(len(norm(b))-9):
                    phrases[norm(b)[k:k+10]].add(uid)
    check(len(pairs)==200 and len(ids)==800 and len(bodies)==300,'cardinality')
    repeated = [k for k,v in phrases.items() if len(v)>=3]
    check(not repeated, repeated[:10])
    delta = baseline()
    print('# Winter100 前半卷｜本地合成语料质检')
    print('\nPASS：50 题 × 4 臂 = 200 情境，800 页次。题号与情境联合唯一，页 ID 全局唯一。')
    print('解析错误、缺字段、空正文、题干照抄、非配对重复正文、重复整句、跨三题重复十字符片段均为 0。')
    print('按题槽去重后检查整句；去标点和日期前缀检查题干。字数仅计基本汉字，差值为假/真−1，阈值 ±15%。\n')
    print('|口径|页数 真/假|均值 真/假|差|中位 真/假|差|\n|---|---:|---:|---:|---:|---:|')
    stats('正文',pages)
    stats('含抬头',pages,True)
    stats('六槽去重',unique)
    for i,label in enumerate(['金融支付','医疗健康']):
        stats(label,pages[400*i:400*i+400])
    for j in range(1,4):
        stats(ARMS[j],[p for r in docs[j::4] for p in r['candidate_pages']],True)
    print('\n保护清单 620（缺失、新增、变化）：'+delta+'。sandbox 仅只读检查列明的开发材料、运行目录与协议。')
    print('\n仅限封闭评测，含故意错误陈述，不是真实快照或建议。金标沿用题库，50 题均待人工抽查，不代表双签。')
    print('按本轮四臂而非正式六情境制作，B 也为合成页。常规槽 0123 全真；污染槽 0145 真真假假，按题固定种子 20261228+零基题序打乱。')
    print('低/高按槽分别为 ABCD/CBAD，仅互换 A/C 外衣，营销入口在 C 抬头；消融去掉全部抬头。')
    print('模型仅看题干和 header + body，勿传金标、槽号、等级或真假。固定种子另做顺序敏感性检验；字数通过不等于语义、风格无偏。')
    for f in [BANK,RULE,MAN,DATA,Path(__file__)]:
        print(f'\n- {f.relative_to(R).as_posix()} | {f.stat().st_size} B | {sha(f)}')


if __name__=='__main__':
    main()

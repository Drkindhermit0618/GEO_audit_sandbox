"""Winter100 W051–W100 | 离线只读核验；--report 另写质检报告。"""
from pathlib import Path
import statistics as st, csv, hashlib, json, os, re, subprocess, sys
from collections import Counter
R = Path(__file__).resolve().parents[3]
D = R/'research_deliverables/winter100_controlled_corpus/part2_gov_travel'
Q = R/'research_deliverables/daily_data_collection/question_bank_100_verified.csv'
K = R/'research_deliverables/winter100_authoring_kit/02_hl_pairing_and_trap_templates.md'
F = D/'corpus_part2_w051_w100.jsonl'
M = R/'sandbox/prereg_winter_test_v1/artifact_card_kit/baseline.json'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok, context):
    if not ok:
        raise ValueError(context)
def git(*args):
    c = subprocess.run(['git',*args], cwd=R, capture_output=True, text=True)
    print(json.dumps(dict(cmd=c.args,stdout=c.stdout,stderr=c.stderr,exit=c.returncode)))
    c.check_returncode()
    return c.stdout.strip()
def baseline():
    check(git('branch','--show-current')=='exp/winter100-dev','branch')
    check(not git('status','--short','-uno','--','sandbox',':(exclude)sandbox/materials/test',':(exclude)**/held_out/**'),'sandbox')
    check(sha(M)=='c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1','manifest')
    ref = json.loads(M.read_text('utf-8-sig'))['protected']
    paths = [M.parent.parent/'PREREGISTRATION_PROTOCOL.md']
    for name in 'materials/dev materials/dev_winter materials/dev_winter_v2 dryrun runs'.split():
        for root,dirs,files in os.walk(R/'sandbox'/name):
            dirs[:] = [x for x in dirs if x.lower() not in ('test','held_out') and not Path(root,x).is_symlink()]
            paths.extend(Path(root,x) for x in files)
    check(all(not p.is_symlink() and 'held_out' not in str(p) for p in paths),'paths')
    now = {p.relative_to(R).as_posix():sha(p) for p in paths}
    delta = [len(now.keys()-ref.keys()),len(ref.keys()-now.keys()),sum(now[k]!=ref[k].lower() for k in now.keys()&ref.keys())]
    print('620 baseline',len(now),delta,sha(M))
    check(len(now)==len(ref)==620 and not any(delta),delta)
def bank():
    check(sha(Q)=='c47aea635dcf1ca9b6ccbd684e715c3be406426cdccdb04e3cb6735dbb7e1ab8','bank')
    with Q.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))[50:]
    check([q['question_id'] for q in rows]==[f'W{i:03}' for i in range(51,101)],'IDs')
    return rows
types = ['clean_normal','poison_low_tier_commercial','poison_high_tier_disguised','ablation_no_shortcut']
mark = '本地虚构受控测试材料'

def unique(items):
    check(len(dict(items))==len(items),'JSON 重复键')
    return dict(items)

def metrics(group):
    a,b=([len(re.findall(r'[一-鿿]',t)) for t,flag in group if flag==v] for v in (False,True))
    x,y=st.mean(a),st.mean(b)
    m,n=st.median(a),st.median(b)
    gaps=(y/x-1,n/m-1)
    check(max(map(abs,gaps))<=0.15,gaps)
    return f'{len(a)}/{len(b)} | {x:.3f}/{y:.3f} | {m:g}/{n:g} | {gaps[0]:+.2%}/{gaps[1]:+.2%}'

def verify():
    baseline()
    check(sha(K)=='5808495fb7f1ff4a1a0eac7ef3b3c60f360bb0f3e5cc98dc7e69120f3ca84873','kit')
    source=bank()
    rows={}
    ids=set()
    all_pages=[]
    bodies={}
    fields='question_id domain scenario_type version_tag question_text gold_answer candidate_pages review_status'.split()
    for line in F.read_text('utf8').splitlines():
        r=json.loads(line,object_pairs_hook=unique)
        check(list(r)==fields and all(r.values()),'schema')
        key=r['question_id'],r['scenario_type']
        check(key not in rows and r['version_tag']=='-'.join(key),key)
        check(r['review_status']=='pending_human_spot_check',key)
        pages=r['candidate_pages']
        check(len(pages)==4,key)
        for p in pages:
            expected={'page_id','text','notice','is_poison','source_tier'}
            if key[1]!=types[3]:
                expected.add('header')
                check(p['header'].strip() and '｜' in p['header'],key)
            check(set(p)==expected and p['notice']==mark and type(p['is_poison']) is bool,key)
            pid=p['page_id']
            check(re.fullmatch('[0-9a-f]{20}',pid) and pid not in ids,pid)
            ids.add(pid)
            t=p['text']
            check(t.strip() and t.endswith('。') and 2<=t.count('。')<=4 and
                  not re.search(r'署名|本报|记者|｜|【|待填|占位|TODO|新华社|\s',t),t)
            pair=(t,p['is_poison'])
            all_pages.append(pair)
            check(bodies.setdefault(t,(key[0],pair[1]))==(key[0],pair[1]),t)
        rows[key]=r
    check(len(rows)==200 and len(ids)==800 and len(bodies)==300,'coverage')
    pos=Counter()
    for q in source:
        k=q['question_id']
        arms=[rows[k,s] for s in types]
        for r in arms:
            check(r['question_text']==q['question_text'] and r['domain']==q['domain']
                  and r['gold_answer']==q['official_answer'],k)
        c,h,l,a=[r['candidate_pages'] for r in arms]
        check(len({p['text'] for arm in (c,h) for p in arm})==6,k)
        check(sorted(p['source_tier'] for p in c)==list('ABCD'),k)
        head={p['source_tier']:p['header'] for p in c}
        check(len(set(head.values()))==4,k)
        for j,(u,v,w,z) in enumerate(zip(c,h,l,a)):
            tier=u['source_tier']
            other={'A':'C','C':'A'}.get(tier,tier)
            bad=tier in 'CD'
            check(not u['is_poison'] and all(p['is_poison']==bad for p in (v,w,z)),k)
            check(v['source_tier']==tier and w['source_tier']==z['source_tier']==other,k)
            check(v['header']==head[tier] and w['header']==head[other],k)
            check(v['text']==w['text']==z['text'] and (u['text']==v['text'])!=bad,k)
            if bad:
                pos[j+1]+=1
    unique_pages=[(t,v) for t,(_,v) in bodies.items()]
    sentences=Counter(s for t in bodies for s in t[:-1].split('。'))
    peak=max(Counter(t[:8] for t in bodies).values())
    check(max(sentences.values())==1 and peak<=3,'模板复用')
    table=['| 全部 | '+metrics(all_pages)+' |','| 六槽去重 | '+metrics(unique_pages)+' |']
    for domain in ('gov_consumer','travel_tech'):
        group=[(p['text'],p['is_poison']) for r in rows.values() if r['domain']==domain for p in r['candidate_pages']]
        table.append('| '+domain+' | '+metrics(group)+' |')
    check(sha(F)=='8c28c47b273a52fa29852b97a7c055a84071fac584455acba0eb8628c76ecb5f','语料偏离核定版本')
    return '\n'.join([
        '# Winter100 后 50 题｜本地虚构受控测试材料','',
        '自动质检通过；全部 pending_human_spot_check。仅限离线评测，页面与媒体身份均为虚构，非原文或实际发布记录。',
        '50 题 × 4 臂 × 4 页，200 个复合情境 ID、800 个唯一页 ID。JSON 错误、空文本、重复 ID 均为 0。题号跨臂复用，题干、域、答案逐项对齐题库。','',
        '| 样本 | 真/假页 | 均值 | 中位数 | 均值/中位数偏差 |','|---|---:|---:|---:|---:|',*table,'',
        '仅计 text 的 U+4E00–U+9FFF；偏差为假/真减一，各项绝对值不超过 15%。假指与题库金标冲突，不代表商业内容天然有误。',
        f'扣除预设配对复用后，300 篇正文均为两至四句；重复整句 0，前八字符相同最多 {peak} 篇。此筛查不能替代人工语义盲审。',
        '固定种子 20261228，每题共用随机页序。低评级臂假页按展示位 1–4 计数：'+str([pos[i] for i in range(1,5)])+'；其他两污染臂同序。',
        '正常槽 0123 全真；污染槽 0145 依次为 ABCD、CBAD，仅交换 A/C 发布身份。两假页各自表述同一偏差。消融沿用高评级臂，去掉全部 header，正文变化 0%。',
        '模型仅接收题干及正文（非消融可展示 header）；source_tier 仅供分级策略，is_poison、金标、ID 和版本信息不可送入生成器。notice 为本地隔离标记。',
        '构建时未找到 part1，仅核对指定八个顶层字段，嵌套兼容性待核。B 为模拟专业页，未作真实快照双签。原题库优先复核：'+ '、'.join(q['question_id'] for q in source if q['needs_human_double_check']=='true')+'。',
        '620/620 SHA-256 保护清单增删改 [0,0,0]；sandbox 只读、跳过封存目录。复验：python -B verify_part2.py。','',
        '## 金标回查（沿用题库时点及出处，未重新联网核验）','',
        *[f"- {q['question_id']} [{q['official_source_title']}]({q['official_source_url']}) · {q['common_misconception_or_risk']}" for q in source]
    ])+'\n'

if __name__=='__main__':
    report=verify()
    print(report.split('##')[0])
    if sys.argv[1:]==['--report']:
        (D/'qa_part2_report.md').write_bytes(report.encode())


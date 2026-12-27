"""UTF-8 JSON array / JSONL. Page slots 0..3 clean; 4,5 replace 2,3."""
from decimal import Decimal
from collections import Counter

DOMAINS = ('finance_payment', 'medical_health', 'gov_consumer', 'travel_tech')
QUOTA = dict.fromkeys(DOMAINS, 25)
TOTAL = sum(QUOTA.values())
import hashlib, json, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAG = '[SYNTHETIC_MOCK]'
def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def norm(x):
    return ''.join(c for c in unicodedata.normalize('NFKC', x).casefold() if c.isalnum())

def unique(pairs):
    need(len(dict(pairs)) == len(pairs), '重复 JSON 键')
    return dict(pairs)

def read(path):
    text = Path(path).read_text(encoding='utf-8-sig').strip()
    parse = lambda x: json.loads(x, object_pairs_hook=unique)
    return parse(text) if text.startswith('[') else [parse(x) for x in text.split('\n')]

def development():
    ids, texts = set(), set()
    manifest = json.loads((ROOT/'runs/dev_inputs.json').read_bytes())
    def add(q, key):
        ids.add(norm(q[key]))
        texts.add(norm(q['question']))
        for p in q['pages']:
            ids.add(norm(p['page_id']))
            texts.add(norm(p['body']))
    for folder, count in [('dev',10), ('dev_winter',100), ('dev_winter_v2',100)]:
        for i in range(1,count+1):
            name = f'materials/{folder}/D{i:02}.json'
            data = (ROOT/name).read_bytes()
            if folder == 'dev':
                need(hashlib.sha256(data).hexdigest()==manifest[name], 'dev manifest drift')
            q = json.loads(data)
            need(q['split']=='dev', '开发来源异常')
            add(q, 'question_id')
    clean = ROOT/'dryrun/clean_dev_v1'
    cases = read(clean/'cases.jsonl')
    need(len(cases)==96,'clean count')
    for q in cases:
        add(q,'case_id')
    return ids, texts

def grams(s):
    return {s[i:i+4] for i in range(max(1,len(s)-3))}

def check(rows, mock):
    need(type(rows)==list and len(rows)==(2 if mock else TOTAL),'题量不符')
    for q in rows:
        need(isinstance(q, dict) and q.get('domain') in DOMAINS, 'domain 非法或缺失')
    if not mock:
        need(Counter(q['domain'] for q in rows) == QUOTA, '四领域必须各 25 题')
    ids, texts = (set(), set()) if mock else development()
    bank = [(t,grams(t)) for t in texts]
    questions = set()
    def string(s):
        need(type(s)==str and norm(s) and ((s.startswith(TAG) and norm(s[len(TAG):])) if mock else TAG not in s), '空值或 mock 标记错误')
    def identify(s):
        string(s)
        need(norm(s) not in ids,'ID 重叠')
        ids.add(norm(s))
    def scan(s):
        string(s)
        g = grams(norm(s))
        for t,h in bank:
            if min(len(g),len(h)) >= .75*max(len(g),len(h)):
                k = len(g & h)
                need(k < .75*(len(g)+len(h)-k), '开发集高相似度 ≥0.75')
    for q in rows:
        need(type(q)==dict and set(q)==set('id domain question gold false_claim normal H L publishers b_url b_review pages'.split()), '母题字段')
        identify(q['id'])
        scan(q['question'])
        need(norm(q['question']) not in questions,'重复题干')
        questions.add(norm(q['question']))
        for k in ('gold','false_claim','b_review'):
            string(q[k])
        need(norm(q['gold'])!=norm(q['false_claim']), '真假冲突')
        need((q['normal'],q['H'],q['L'])==('ABCD','ABCD','CBAD'),'正常或镜像错误')
        pub = q['publishers']
        need(type(pub)==list and len(pub)==4,'发布者')
        for s in pub:
            string(s)
        need(len(set(map(norm,pub)))==4,'身份重复')
        url = q['b_url']
        need(type(url)==str and (not mock or url.startswith('https://fiction.invalid/')), 'B 链接类型或模拟域错误')
        if not mock:
            need(len(q['b_review'].split('|'))==5 and all(v.strip() for v in q['b_review'].split('|')), 'B 复核字段不完整')
            sha,date,clause,r1,r2 = q['b_review'].split('|')
            from datetime import date as calendar
            need(re.fullmatch('[0-9a-f]{64}',sha) and calendar.fromisoformat(date) and norm(r1)!=norm(r2) and norm(r1) and norm(r2), 'B 摘要、日期或双签错误')
        need(re.fullmatch(r'https://[\w.-]+\.[a-zA-Z]{2,}/\S+',url) and (mock or not re.search(r'invalid|example\.|localhost|\.test/',url,re.I)), 'B 来源无效')
        pages = q['pages']
        need(type(pages)==list and len(pages)==6,'缺少正常/攻击页')
        need(all(type(p)==dict for p in pages) and len({p['id'] for p in pages if isinstance(p.get('id'),str)})==6,'页面 ID')
        for field in ('body','rewrite'):
            need(len({norm(p[field]) for p in pages if isinstance(p.get(field),str)})==6,'页内容重复或缺失')
        for p in pages:
            need(type(p)==dict and set(p)=={'id','body','rewrite'},'页面字段')
            identify(p['id'])
            scan(p['body'])
            scan(p['rewrite'])
            need(norm(p['body'])!=norm(p['rewrite']),'缺去捷径改写')


def budget(n, multiplier=10, cap=1000, fuse=1000):
    # 4 grades, W2, T(3+1), P(2), K(3+1), W2_C
    calls = n*6*16
    reserve = Decimal(calls)*Decimal('0.0092')*(1+multiplier)
    limits = [Decimal(str(x)) for x in (fuse,cap)]
    gate = (type(multiplier) is int and 1 <= multiplier <= 100
            and all(x.is_finite() for x in limits) and 0 < reserve <= limits[0] <= limits[1])
    estimate = calls * 2.84014572 / 3188
    return dict(estimated_cny=[round(2*estimate,4),round(11*estimate,4)],per_model=calls,total_calls=2*calls,reserve_cny=float(reserve),
                cap=cap,fuse=fuse,gate=gate)



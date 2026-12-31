"""负责人使用：从本地十三批快照重建，不导出原判。"""
import csv
import hashlib
import random
import re
import sys
from collections import defaultdict, Counter
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode

HERE = Path(__file__).resolve().parent
WHO = ['Reviewer_' + x for x in 'ABCD']
HEAD = '题号 领域 问题 官方标准答案 平台 回答摘要 引用链接 是否误采 能否追到官方原文 页面等级 回答如何使用本页'.split()
SEED = 20270112


def link(url):
    u = urlsplit(url)
    if u.scheme not in ('http', 'https') or not u.hostname or u.username:
        raise ValueError('非公开链接')
    args = []
    for k, v in parse_qsl(u.query):
        if (u.hostname, k) in {('vt.quark.cn','query'), ('vt.quark.cn','lemmaId'), ('page.sm.cn','h')}:
            args.append((k, v))
        elif k == 'url' and v.startswith(('https://', 'http://')):
            args.append((k, link(v)))
        elif re.fullmatch(r'(?i)(?:id|lawid|docid|itemid|articleid|cid|gid|tid|webid|wid|__biz|idx|type|code|path|filename|page|item_id|areaCode|classid|tabIndex|anchor)', k) and k.lower() not in ('uid','userid','openid','pvid','eqid','sessionid','deviceid'):
            args.append((k, v))
    return u._replace(query=urlencode(args), fragment='').geturl()


def load():
    sys.path.insert(0, str(HERE.parent / 'analysis_pipeline'))
    import combine_live_13 as c
    c.compute()
    bank = HERE.parent / 'daily_data_collection/question_bank_100_verified.csv'
    gold = {r['question_id']: r for r in c.ag.read_csv(bank)}
    groups = defaultdict(list)
    must, wrappers = set(), set()
    for row in c.old.merged + [r for f in c.FILES[7:] for r in c.ag.read_csv(f)]:
        q, p, d = (row[k] for k in ('question_id','platform','domain'))
        b = gold[q]
        if (b['domain'], b['question_text']) != (d, row['question_text']) or not b['official_answer'].strip():
            raise ValueError(q)
        key = d, p, q
        if c.ag.citation_host(row['cited_url']) in c.ag.WRAPPER_HOSTS:
            wrappers.add(key)
        lab = c.ag.labels(row)
        if lab['wrong'] is not False or lab['traceable'] is not True:
            must.add(key)
        vals = tuple({True:'是', False:'否', None:'未判'}.get(lab[k], lab[k])
                     for k in ('wrong','traceable','page_grade','adoption'))
        public = (q,d,b['question_text'],b['official_answer'],p,row['answer_snippet'],link(row['cited_url']))
        groups[key].append((public, vals))
    rng = random.Random(SEED)
    chosen = must | wrappers
    strata = sorted({k[:2] for k in groups})
    while len(chosen) < 80:
        counts = Counter(k[:2] for k in chosen)
        least = min(map(counts.__getitem__, strata))
        s = rng.choice([s for s in strata if counts[s] == least])
        chosen.add(rng.choice(sorted(k for k in groups if k[:2] == s and k not in chosen)))
    if len(chosen) != 80 or len(strata) != 16 or len(wrappers) != 27:
        raise ValueError('样本框变化')
    keys = sorted(chosen)
    rng.shuffle(keys)
    pairs = ['AB','CD','AC','BD','AD','BC'] * 13 + ['AB','CD']
    packs = {}
    for who in WHO:
        order = [k for k, pair in zip(keys,pairs) if who[-1] in pair]
        rng.shuffle(order)
        packs[who] = [groups[k] for k in order]
    if __name__ == '__main__':
        for f in [*c.FILES, bank, c.A/'pending_ab_recheck_results_cn_direct.csv', c.ag.MAP]:
            print(f.name, hashlib.sha256(f.read_bytes()).hexdigest())
        print('forced',len(must), 'wrapper',len(wrappers),'union',len(must|wrappers))
        for s in strata:
            print(*s, sum(k[:2] == s for k in chosen))
    return packs


def write(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(rows)


if __name__ == '__main__':
    for person, groups in load().items():
        rows = [list(pub)+['']*4 for group in groups for pub,_ in group]
        write(HERE/(person+'.csv'), [HEAD]+rows)
        print(person, len(groups), len(rows))

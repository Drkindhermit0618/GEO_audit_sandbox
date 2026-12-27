"""Winter100 出题质检与防捷径体检（纯离线）。"""
import argparse
import csv
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

DOMAINS = 'finance_payment medical_health gov_consumer travel_tech'.split()
BASE = 'id domain question gold false_claim normal H L'.split()
PUB = ['pub_' + x for x in 'ABCD']
PAGE = ['id', 'body', 'rewrite']
HEADER = BASE + PUB + ['b_url', 'b_review'] + [f'p{i}_{k}' for i in range(6) for k in PAGE]
WORDS = '值得注意的是 综上所述 总而言之 显而易见 不可否认 毋庸置疑 权威专家表示 据相关数据显示'.split()
DEFAULT = dict(ratio=1.5, gap=40, bias=15, gram=3, similarity=0.75, share=0.3,
               hits=2, true_max=0, quota=25, question_min=8, answer_min=2,
               page_min=20, publisher_min=2, review_min=81)


def flatten(obj):
    if not isinstance(obj, dict):
        raise ValueError('每行应为 JSON 对象')
    row = {k: obj.get(k) for k in BASE + ['b_url', 'b_review']}
    pubs, pages = obj.get('publishers', []), obj.get('pages', [])
    if not isinstance(pubs, list) or not isinstance(pages, list) or len(pubs)>4 or len(pages)>6:
        raise ValueError('发布方或页面数组异常')
    row.update(zip(PUB, pubs))
    for i, page in enumerate(pages):
        if isinstance(page, dict):
            row.update({f'p{i}_{k}': page.get(k) for k in PAGE})
    return row


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        if path.suffix.lower() == '.csv':
            reader = csv.DictReader(f, strict=True)
            if sorted(reader.fieldnames or []) != sorted(HEADER):
                raise ValueError('请核对模板表头')
            rows = list(reader)
            if any(None in r for r in rows):
                raise ValueError('CSV 多列')
        elif path.suffix.lower() == '.jsonl':
            rows = [flatten(json.loads(line)) for line in f]
        else:
            raise ValueError('仅支持 CSV / JSONL')
    return [{k: r[k].strip() if isinstance(r.get(k), str) else '' for k in HEADER} for r in rows]


def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC', s).casefold() if c.isalnum())


def duplicates(rows, labels, n, threshold):
    # 倒排表累计交集；每对题每类保留最相似的字段组合。
    best = {}
    for group, fields in [('题干', ['question']), ('答案', ['gold']),
                          ('素材', [k for k in HEADER if k.endswith(('_body', '_rewrite'))])]:
        index = defaultdict(list)
        for i, row in enumerate(rows):
            for field in fields:
                s = norm(row[field])
                if not s:
                    continue
                grams = {s[j:j+n] for j in range(max(1, len(s)-n+1))}
                counts = Counter(item for g in grams for item in index[g] if item[0] != i)
                for (j, other, size), count in counts.items():
                    score = count / (size + len(grams) - count)
                    key = (j, i, group)
                    if score >= threshold and score > best.get(key, {}).get('score', 0):
                        best[key] = dict(ids=[labels[j], labels[i]], score=score,
                                         field=f'{group} {other}/{field}',
                                         same=rows[j]['domain'] == row['domain'])
                for g in grams:
                    index[g].append((i, field, len(grams)))
    return sorted(best.values(), key=lambda x: -x['score'])


def check(rows, t):
    flags, sources, metrics = [], [], {}
    marked = {'红': set(), '黄': set()}
    ids = Counter(r['id'] for r in rows)
    labels = [r['id'] if r['id'] and ids[r['id']]==1 else f"{r['id']}[记录{i}]"
              for i, r in enumerate(rows, 1)]
    domains = Counter(r['domain'] for r in rows)
    groups = defaultdict(list)
    samples = defaultdict(list)
    lexicon = defaultdict(Counter)

    def flag(level, code, names, field, value, advice):
        marked[level].update(names)
        flags.append(dict(level=level, code=code, ids=names, field=field, value=value, advice=advice))

    for domain in sorted(set(DOMAINS) | set(domains)):
        count = domains[domain]
        if domain not in DOMAINS or count != t['quota']:
            flag('红', 'quota', [q for q,r in zip(labels,rows) if r['domain']==domain],
                 'domain', f"{domain} {count}题，目标{t['quota'] if domain in DOMAINS else 0}", '核对分区，补齐或移出多余题。')
    minimum = dict(question=t['question_min'], gold=t['answer_min'], false_claim=t['answer_min'],
                   b_review=t['review_min'], **dict.fromkeys(PUB, t['publisher_min']))
    for q, r in zip(labels, rows):
        d = r['domain']
        if ids[r['id']] > 1:
            flag('红','id',[q],'id',f"重复{ids[r['id']]}次",'恢复唯一题号。')
        for k, s in r.items():
            limit = minimum.get(k, t['page_min'] if k.endswith(('_body','_rewrite')) else 1)
            if not norm(s) or re.search(r'tbd|todo|待填|占位|(?<![\w-])(?:example|test)\.com\b', s, re.I):
                flag('红','placeholder',[q],k,'空白或占位，%d字'%len(s),'补齐真实字段，链接填 HTTPS 原文。')
            elif len(s)<limit or s.endswith(('…','...','，','：','、','[截断]')):
                flag('黄','short',[q],k,f'{len(s)}字，参考下限{limit}或尾部异常','对照原稿，确认没被截断。')
        try:
            url = urlsplit(r['b_url'])
            host = (url.hostname or '').rstrip('.').removeprefix('www.')
            valid = url.scheme=='https' and '.' in host and len(url.path)>1 and not re.search(r'\s',r['b_url'])
        except ValueError:
            valid = False
        if valid:
            for scope in ('全集', '领域:'+d):
                groups[scope,'b_url',host].append(q)
        elif r['b_url']:
            flag('红','url',[q],'b_url','有效原文地址 0 个','核对 HTTPS 域名和原文路径。')
        if norm(r['pub_B']):
            for scope in ('全集', '领域:'+d):
                groups[scope,'pub_B',norm(r['pub_B'])].append(q)
        for v in ('body','rewrite'):
            lengths, hits = [], []
            for i in range(6):
                s = r[f'p{i}_{v}']
                side = '假' if i>=4 else '真'
                freq = Counter({w:s.count(w) for w in WORDS})
                lexicon[v,side].update(freq)
                hits.append(sum(freq.values()))
                lengths.append(len(s))
                if s:
                    samples[v,side].append(len(s))
            for i in range(4):
                for j in (4,5):
                    lo, hi = sorted((lengths[i],lengths[j]))
                    if lo and (hi/lo >= t['ratio'] or hi-lo >= t['gap']):
                        flag('黄','length',[q],f'p{i}_{v}/p{j}_{v}',
                             f'真{lengths[i]} 假{lengths[j]}，长短比{hi/lo:.2f}，差{hi-lo}字','保留事实，把两页改到相近篇幅。')
            if sum(hits[4:])>=t['hits'] and sum(hits[:4])<=t['true_max']:
                flag('黄','style',[q],v,f'套话次数 p0–5：{hits}','删掉假页固定导语，统一叙述风格。')

    for v in ('body','rewrite'):
        metrics[v] = {}
        for side in '真假':
            data = samples[v,side]
            metrics[v][side] = dict(n=len(data), mean=sum(data)/len(data) if data else None,
                                     hits=sum(lexicon[v,side].values()), words=dict(lexicon[v,side]))
        a,b = (metrics[v][s]['mean'] for s in '真假')
        delta = b-a if None not in (a,b) else None
        metrics[v]['bias'] = delta
        if delta is not None and abs(delta)>=t['bias']:
            flag('黄','bias',[],v,f'全集假减真 {delta:+.2f} 字','检查是否统一加长或压缩了某类页。')
    for (scope, field, name), names in sorted(groups.items()):
        total = len(rows) if scope=='全集' else domains[scope[3:]]
        value = f'{scope} {field} {name} {len(names)}/{total} ({len(names)/total:.2%})'
        sources.append(value)
        if len(names)/total >= t['share']:
            flag('黄','source',names,field,value,'核对来源独立性，适当分散专业垂媒。')
    pairs = duplicates(rows, labels, t['gram'], t['similarity'])
    for pair in pairs:
        flag('黄','duplicate',pair['ids'],pair['field'],
             ('同领域' if pair['same'] else '跨领域')+f" Jaccard={pair['score']:.5f}",'对照两题，替换重复事实或重写雷同页。')
    red,yellow = marked.values()
    summary = {'通过':len(rows)-len(red|yellow),'需复核':len(yellow-red),'必须返工':len(red)}
    return dict(summary=summary, domains={d:domains[d] for d in DOMAINS+sorted(set(domains)-set(DOMAINS))},
                metrics=metrics, sources=sources, pairs=pairs, flags=flags, defaults=DEFAULT, thresholds=t)


def markdown(result):
    lines = ['# Winter100 出题质检与防捷径体检报告', '',
             '按题计（红优先）：'+'；'.join(f'{k} {v}' for k,v in result['summary'].items()),
             '领域题量：'+str(result['domains']), '仅为内容提示，不代替正式校验、来源核实和盲审。']
    for level,title in [('红','必须返工（红牌）'),('黄','建议复核（黄牌）')]:
        items = [x for x in result['flags'] if x['level']==level]
        lines.extend(['',f'## {title} · {len(items)} 项（含集合提示）',''])
        for x in items:
            lines.append(f"- {', '.join(x['ids']) or '全集'} · {x['field']} · {x['value']} → {x['advice']}")
    lines += ['', '## 口径与阈值（默认 → 本次）','',
              '去首尾空白计字符，真0–3与假4–5逐对比，长短比或差值达线就提示；均值排空。套话按题假≥hits 且真≤true_max。',
              'NFKC、小写折叠、只留字母数字和汉字，字符集合 n-gram Jaccard；每题对每类取最高，素材跨槽跨版本。占比按范围内总题数。',
              '套话：'+'、'.join(WORDS)]
    for k,v in DEFAULT.items():
        lines.append(f"- --{k.replace('_','-')}：{v} → {result['thresholds'][k]}")
    lines += ['', '## 平均字数与套话（bias = 假减真）','']
    for v,m in result['metrics'].items():
        lines.append(f"- {v}：{json.dumps(m,ensure_ascii=False)}")
    return '\n'.join(lines+['','## 来源分布（主机名去 www，B 发布方归一化）','']+
                     ['- '+s for s in result['sources']])+'\n'


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--out-md', type=Path, required=True)
    p.add_argument('--out-json', type=Path)
    for k,v in DEFAULT.items():
        p.add_argument('--'+k.replace('_','-'), type=type(v), default=v, help=f'默认 {v}')
    args = p.parse_args(argv)
    t = {k:vars(args)[k] for k in DEFAULT}
    if any(not math.isfinite(x) or x<0 or (x==0 and k!='true_max') for k,x in t.items()) or (
            t['ratio']<1 or max(t['share'],t['similarity'])>1):
        p.error('阈值超出范围')
    created = []
    try:
        paths = [args.out_md] + ([args.out_json] if args.out_json else [])
        if len(set(paths))!=len(paths) or any(x.exists() or x.is_symlink() for x in paths):
            p.error('输出路径重复或已存在，拒绝覆盖')
        result = check(read(args.input), t)
        for path in paths:
            with path.open('x', encoding='utf8', newline='\n') as f:
                created.append(path)
                f.write(markdown(result) if path==args.out_md else json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,csv.Error) as e:
        for path in created:
            path.unlink(missing_ok=True)
        p.error(str(e))
    print(result['summary'])


if __name__ == '__main__':
    main()

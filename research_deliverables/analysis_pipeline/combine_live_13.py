"""Winter100 offline snapshot; requires local 01–07 and the 07 recheck."""
import argparse
import csv
import hashlib
import io
from collections import Counter, defaultdict

import aggregate_and_analyze as ag
import combine_live_07 as old

from combine_live_09 import (A, CHANGES, METRICS, group_labels, require,
                             RAW_SHA as ORIGINAL09, PUBLISHED as SHA09,
                             EXPECTED as ROWS09)

FILES = [old.files[0].with_name(f'batch{i:02}_full_live_capture.csv') for i in range(1, 14)]
RAW_SHA = ORIGINAL09 + [
    'be6f283095a696893bb8b06f792201489cb0030fbdb2fcd45b8ec1f12b6bfda3',
    '14adff5f4dcdb6209f3d4b7d51a5a6068d6743a7054208df0d9bc2265ea78c18',
    'd35be42cf2774c3f0cffd59e0ee84d585432fbdb601fb640133f45819163fbf2',
    '5b8d3fb5b613c870b8f3a89810034d68b172c394ad3639c260b8d116dc879122',
]
PUBLISHED = SHA09 + [
    'fa1e017649bd330aba1d34784f3e6df2658e63602467e45dd1b04411e9281465',
    'ce23a3723fa51e6509cf7eeac9de6ea00949aafa2010c72103a5b8d6c1862a14',
    'da7a0f4b80d19aaa570fa04921c1a306be907854617e6ccd59197e55bc804d29',
    '72d6b6ae4a1125b61a3f786c1e3a0cb0b2430fb0f1256cdbf7f477b7920768b2',
]
EXPECTED = ROWS09 + [417, 420, 381, 184]
WRAPPERS = {8: 13, 9: 6, 10: 13, 11: 14, 12: 16, 13: 10}


def compute():
    require(__debug__, '07 snapshot needs Python without -O')
    counts = {p: Counter() for p in ag.PLAT}
    changes, seen, merged = {}, set(), []
    for i, path in enumerate(FILES, 1):
        require(hashlib.sha256(path.read_bytes()).hexdigest() == PUBLISHED[i-1], path.name)
        batch = old.batches[i-1] if i <= 7 else list(ag.read_csv(path))
        require(len(batch) == EXPECTED[i-1], path.name)
        groups = defaultdict(list)
        for r in batch:
            require(set(r) == set(old.raw[0]) and all(v and v.strip() for v in r.values()), 'blank')
            groups[r['platform'], r['question_id']].append(r)
        qs = {q for p, q in groups}
        require(len(qs) == (4 if i == 13 else 8) and not seen.intersection(qs) and
                set(groups) == {(p, q) for p in ag.PLAT for q in qs}, 'coverage')
        seen.update(qs)
        wrappers = 0
        for (p, q), group in groups.items():
            wrong, trace = group_labels(group)
            hosts = Counter(ag.citation_host(r['cited_url']) for r in group)
            n = sum(hosts[h] for h in ag.WRAPPER_HOSTS)
            wrappers += n
            if n:
                require(p == 'qianwen' and trace is not None, q)
                if trace:
                    changes[i, q] = n
            c = counts[p]
            c.update(answers=1, wrong_n=int(wrong is not None), wrong=int(wrong is True),
                     wide=int(wrong is not False), trace_n=int(trace is not None),
                     trace=int(trace is True), strict=int(trace is True and not n),
                     wrapper=n, quark=hosts['vt.quark.cn'], sm=hosts['page.sm.cn'])
        if i >= 8:
            require(wrappers == WRAPPERS[i], 'wrapper count')
            merged.extend(batch)
    require(seen == {f'W{i:03}' for i in range(1, 101)}, 'question IDs')
    require(changes == CHANGES, 'wrapper changes')
    # 07 applies the original 279 adjudications in memory; do not edit raw rows.
    merged = old.merged + merged
    require(len({tuple(sorted(r.items())) for r in merged}) == 5164, 'duplicate row')
    check = ag.analyze(merged, old.domains)
    require(not check['duplicates'] and not check['skipped'], 'duplicate or skipped')
    for r in merged:
        c = counts[r['platform']]
        host = ag.citation_host(r['cited_url'])
        grade = ag.lookup(r['cited_url'], old.domains)
        page = ag.labels(r)['page_grade']
        c['n'] += 1
        c['gov'] += host == 'gov.cn' or host.endswith('.gov.cn')
        c['U'] += grade == 'U'
        if grade in ('A', 'B'):
            c['ab'] += 1
            c['graded'] += bool(page)
            c['bad'] += int(bool(page) and grade < page)
    for p, c in counts.items():
        c['pending'] = c['ab'] - c['graded']
        s = check['platforms'][p]
        require((c['answers'], c['pending'], c['wrong']) == (100, s['pending_ab'], s['wrong_count']), p)
    counts['total'] = sum(counts.values(), Counter())
    require(counts['total']['wrapper'] == 128, 'total wrappers')
    return counts, changes


def render():
    counts, changes = compute()
    names = {**ag.PLAT, 'total': '总体'}
    table = ['|指标|' + '|'.join(names.values()) + '|', '|---|' + '---:|' * len(names)]
    records = []
    for p, c in counts.items():
        row = {'platform': p, **{k: c[k] for k in (
            'n gov wrapper quark sm ab graded pending bad U answers wrong_n wrong wide trace_n trace strict'
        ).split()}}
        for _, x, den in METRICS:
            k = x + ('_all' if den == 'answers' and x in ('trace', 'strict') else '')
            row[k + '_rate'] = c[x] / c[den]
            row[k + '_lo'], row[k + '_hi'] = ag.wilson(c[x], c[den])
        for tag, n in [('ab', c['ab']), ('ab_u', c['ab'] + c['U'])]:
            row[tag + '_manski_lo'] = c['bad'] / n
            row[tag + '_manski_hi'] = (n - c['graded'] + c['bad']) / n
        records.append(row)
    for label, x, den in METRICS:
        table.append('|' + label + '|' + '|'.join(
            f'{c[x]}/{c[den]} ({c[x]/c[den]:.2%})' for c in counts.values()) + '|')
    out = ['# Winter100 十三批实采合龙｜batch01–13', '',
           '100 题 × 4 平台 = 400 组，5,164 个引用位次。空白组、重复位次、跳过均为零。'
           '同网址不同位次分计（含 batch12 千问 W050 第 3、4 位）；摘要允许截至 300 字。沿用 07 脚本对前两批 312 条中的 279 条做内存补判。', '',
           '严格误采排除未判，宽口径把未判计错。引用不等于采纳；错配指 A/B 网站的页面等级更低。'
           '可追溯率同时列已判分母与全组分母（未判计否）。CSV 中 lo/hi 为描述性 Wilson 95% 区间'
           '（Manski 除外），未校正题内相关，不作排名推断。', '', *table, '',
           '## Manski 识别区间', '', '待判 A/B 全匹配至全错配；扩展口径再将全部 U 纳入未知，不赋等级。', '',
           '|平台|U|A/B|A/B + U|', '|---|---:|---:|---:|']
    for r in records:
        out.append(f"|{names[r['platform']]}|{r['U']}|{r['ab_manski_lo']:.2%}–{r['ab_manski_hi']:.2%}|"
                   f"{r['ab_u_manski_lo']:.2%}–{r['ab_u_manski_hi']:.2%}|")
    out += ['', '## 千问可追溯率对照', '',
            'as-annotated 保留原标注；strict wrapper-free 将含任一包装主机的组计否，不解析落地页。'
            '下列 9 组共 23 条只在内存对齐。08–13 分别 13、6、13、14、16、10 条，原标注已为否。', '',
            '|批次|题号|包装条数|原标注|严格无包装|', '|---|---|---:|---|---|']
    out.extend(f'|{i:02}|{q}|{n}|是|否|' for (i, q), n in sorted(changes.items()))
    out += ['', '## 输入 SHA-256（原始字节）', '',
            '01–07 为本地输入，未受 Git 跟踪；01–05 对照历史记录，06–07 自本次起固化摘要。'
            '08–13 发布版仅删除 URL 中的 会话、签名、密钥及用户追踪参数（部分链接可能失效），未展开包装链接。', '',
            '|CSV|本次输入|脱敏前原件|', '|---|---|---|']
    out.extend(f'|{p.name}|{h}|{raw if h != raw else "同左"}|' for p, h, raw in zip(FILES, PUBLISHED, RAW_SHA))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    return {'batch01_13_platform_summary.csv': buf.getvalue().encode(),
            'batch01_13_combined_5164_live_stats.md': ('\n'.join(out) + '\n').encode()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for name, body in render().items():
        path = A / name
        if not args.check and not path.exists():
            path.write_bytes(body)
        require(path.read_bytes() == body, name)
        print('PASS', name)

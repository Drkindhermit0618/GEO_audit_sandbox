"""Offline nine-batch snapshot. Requires local batches 01–07 and the 07 recheck."""
import argparse
import csv
import hashlib
import io
import re
from collections import Counter, defaultdict

import aggregate_and_analyze as ag
import combine_live_07 as old

A = old.A
FILES = [old.files[0].with_name(f'batch{i:02}_full_live_capture.csv') for i in range(1, 10)]
RAW_SHA = """
f8246a51c5e707ae446e38317b63b1ba5dbc42de7f69294290c68f1235b30b84
015c6d09f08923356ea55f030a9eda7489fd6f6821a54f81e975643bc6697b82
3fbf1406a26b708424a38191f3149e1ad7a110a3ee7600c651b19e18ad95976d
b41fdbabacd74af1f530b9f9de6bcf916fb45fc6333d162857b1d9dba0f2e0ba
149f774a7b751f75d35d53a2c33931e0b9e252f7106ae5596f7717463521fa8c
28ce03b6c6b74f3744e7820b99f0ece8583f31e3e73591dfc8d8854be352d359
9e88f5c0d75581887681686b13d84890adfbbfe844a5b7b13bc7ec6464e017c8
631fe022d1457f4d3bf49d48a979230218732dfe523e0e216df7e409d073d13d
b9452ea0e85fe8e90d4d8393e23e10a8adf102a78e18069ec16ed1b768f8850f
""".split()
PUBLISHED = RAW_SHA[:7] + [
    '90eb0f1542414694fb5e38440b3c8c9cbe57b11510be195bf17733963c78d1c8',
    '49738c95c4ec905621b850d159b33d79076a4922192376b8d631e637493c0a6e',
]
EXPECTED = [435, 423, 430, 404, 429, 390, 424, 427, 400]
CHANGES = {(1, 'W001'): 1, (1, 'W051'): 1, (1, 'W056'): 1, (2, 'W057'): 1,
           (4, 'W004'): 1, (4, 'W034'): 9, (6, 'W044'): 6, (7, 'W037'): 2, (7, 'W062'): 1}
POLLUTION = re.compile(r'请先登录|登录后(才能|继续|查看)|请完成.{0,6}验证|访问频繁|滑动滑块|'
                       r'人机验证|扫码登录|安全验证|请输入验证码|captcha|access denied', re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def group_labels(rows):
    texts = {r['answer_snippet'] for r in rows}
    require(len(texts) == 1 and all(0 < len(s) <= 300 and not POLLUTION.search(s)
                                   for s in texts), 'snippet')
    require([r['citation_rank'] for r in rows] == [str(i+1) for i in range(len(rows))], 'rank')
    labels = {(ag.labels(r)['wrong'], ag.labels(r)['traceable']) for r in rows}
    require(len(labels) == 1, 'label conflict')
    return labels.pop()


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
        require(len(qs) == 8 and not seen.intersection(qs) and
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
            require(wrappers == {8: 13, 9: 6}[i], 'wrapper count')
            merged.extend(batch)
    require(changes == CHANGES, 'wrapper changes')
    # 07 applies the original 279 adjudications in memory; do not edit raw rows.
    merged = old.merged + merged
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
        require((c['answers'], c['pending'], c['wrong']) == (72, s['pending_ab'], s['wrong_count']), p)
    counts['total'] = sum(counts.values(), Counter())
    return counts, changes


METRICS = [
    ('.gov.cn', 'gov', 'n'), ('包装', 'wrapper', 'n'), ('vt.quark.cn', 'quark', 'n'),
    ('page.sm.cn', 'sm', 'n'), ('A/B', 'ab', 'n'), ('已判', 'graded', 'ab'),
    ('待判', 'pending', 'ab'), ('已判错配', 'bad', 'graded'),
    ('严格误采', 'wrong', 'wrong_n'), ('宽误采', 'wide', 'answers'),
    ('原标注（已判）', 'trace', 'trace_n'), ('严格无包装（已判）', 'strict', 'trace_n'),
    ('原标注（全部）', 'trace', 'answers'), ('严格无包装（全部）', 'strict', 'answers')]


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
    out = ['# 九批实采合龙｜batch01–09', '',
           '72 题 × 4 平台 = 288 组，3,762 个引用位次。空白组、重复位次、跳过均为零。'
           '同网址不同位次分计。沿用 07 脚本对前两批 312 条中的 279 条做内存补判。', '',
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
            '下列 9 组共 23 条只在内存对齐。08、09 分别 13、6 条，原标注已为否。', '',
            '|批次|题号|包装条数|原标注|严格无包装|', '|---|---|---:|---|---|']
    out.extend(f'|{i:02}|{q}|{n}|是|否|' for (i, q), n in sorted(changes.items()))
    out += ['', '## 输入 SHA-256（原始字节）', '',
            '01–07 为本地输入，未受 Git 跟踪；01–05 对照历史记录，06–07 自本次起固化摘要。'
            '08–09 发布版仅删除 URL 中的 会话、签名、密钥及用户追踪参数（部分链接可能失效），未展开包装链接。', '',
            '|CSV|本次输入|脱敏前原件|', '|---|---|---|']
    out.extend(f'|{p.name}|{h}|{raw if h != raw else "同左"}|' for p, h, raw in zip(FILES, PUBLISHED, RAW_SHA))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    return {'batch01_09_platform_summary.csv': buf.getvalue().encode(),
            'batch01_09_combined_3762_live_stats.md': ('\n'.join(out) + '\n').encode()}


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

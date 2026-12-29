"""Winter100 离线预审；不加载、不写入 Studio 的正式决定。"""
import hashlib
import json
import re
import unicodedata
import sys
from studio import HERE, ROOT, DATA, PACK, PROBE, questions, domains, changes, table, lines

sys.path.insert(0, str(DATA / 'local_collectors'))
from apply_official_recovery_patch import SOURCE, recovery

CORPUS = ROOT / 'winter100_controlled_corpus'
SNAP = DATA / 'public_web_snapshots/official_sources_100_snapshots.jsonl'
RETRY = PROBE.parent / 'retry_8_results.jsonl'
FILES = [PROBE, RETRY, SNAP, PACK/'review_22_questions.md', PACK/'review_120_domains_pack.csv',
         ROOT/'daily_data_collection/question_bank_100_verified.csv', CORPUS/'clean_eval_v2/body_changes.jsonl',
         HERE/'studio.py', HERE/'pre_audit.py', ROOT/SOURCE, PROBE.parent/'apply_official_recovery_patch.py']
CARD = HERE/'HUMAN_DECISION_CARD.md'
OUT = HERE/'audit_decisions/pre_audited_decisions.json'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def domain(x):
    d, t, p = x['id'], x['suggested_tier'], x['probe']
    e, code = p['error_note'], p['http_status']
    why = []
    if code == '404':
        why.append('404：核入口')
    if 'CertVerification' in e:
        why.append('证书' + ('域名不匹配' if 'mismatch' in e else '过期' if 'expired' in e else '链不可信'))
    if '重定向异常' in e:
        why.append('跳转异常 ' + code)
    if p['redirect_changed_domain']=='True' and not p['normalized_final_domain'].endswith('.'+d):
        why.append('异域→'+p['normalized_final_domain']+'，核评级归属')
    if d in '110.com familydoctor.com.cn fh21.com.cn 66law.cn 64365.com qyer.com mafengwo.cn soyoung.com'.split():
        why.append('C/D：问答或社区 vs 交易获客')
    # 可用性与网站代理等级分开；保留超时及握手失败，不将其解释为身份验证成功。
    ok = p['is_reachable']=='True'
    return dict(choice=None if why else t, proposed=t, org=x['org_name'], ok=ok,
                probe=code or e.split(':')[0], error=e, final_url=p['final_url'],
                reason='；'.join(why) or x['basis_under_tcapt026'])


# 中文、阿拉伯数字按出现次序保留单位；避免把“同一”“一定”当数值。
NUM = re.compile(r'(?:百分之)?(?:\d+(?:\.\d+)?[万亿]?|[零〇一二三四五六七八九十百千万亿两半]+)'
                 r'(?:个?月|小时|分钟|周岁|岁|天|日|年|时|元|块|倍|剂|公斤|瓦时|Wh|%|C|人|座|针|分|周|次|笔|方|趟|个)?', re.I)
GROUPS = {
    '禁止': '不得|不能|不可|禁止|不可以', '免除': '不必|无需|不用',
    '否定': '不|未|没|非|无|别', '允许': '可以|可|能|准许|允许|有权',
    '义务': '必须|须|需|应当|应|还得', '可能': '可能|或许|疑似',
    '上限': '不得超过|上限|不超过|不超|最高|最多', '下限': '不少于|最少|最短|至少',
    '小于': '不足|不到|未到|未满|未达', '大于': '超过|高于', '达到': '年满|满|达到',
    '全额': '全额|全款|全标准|全部自付额|全部|足额|全退', '限定': '仅|只|光凭',
    '条件': '只要|如果|若|的话|除非|前提|符合|满足|凡|才|即使|即便|凭|条件|否则',
    '时界': '之前|之后|以内|届满|最长|起算|期内|(?<=日)内|(?<=天)内|(?<=小时)内',
    '例外': '除外|但|例外|一律|酌情|按情况|一般|通常|原则上',
}
LOOK = {w:k for k,v in GROUPS.items() for w in v.split('|') if not w.startswith('(')}
MARK = re.compile('|'.join(sorted(LOOK, key=len, reverse=True))+r'|(?<=日)内|(?<=天)内|(?<=小时)内')
# 仅替换局部同义片段，不按题号或真假标签放行。
EQUIV = [
    ('按通常','一般'), ('要求时','条件时'), ('对应的','相关的'), ('符合规定','符合条件'), ('符合资格','符合条件'),
    ('未出售','没有出售'), ('不超过','上限'), ('不得超过','上限'), ('不超七人','上限七人'),
    ('不可仅','不得仅'), ('不可以仅','不能以仅'), ('可能不同','未必相同'),
    ('不得收费','应免收费用'), ('不必再出示','可省去出示'), ('一笔打针服务费','打针服务费一次'),
    ('即使3C','若3C'), ('便有权','就能'), ('仅凭','光凭'),
    ('未必需要','不必然等于'),  ('并不代表','不等于'),
    ('不等于全程','并非全程'), ('未必也是当天','不等于仍在当天乘车'),
    ('不足够','不够'),  ('标记清楚的话','标记清楚'), ('若仍符合','仍符合'),
    ('只要标记清楚','标记清楚'), ('只要学籍还在就能','保留学籍的话还能'), ('个月照常扣','个月也能扣'), ('同一天','一致'),
    ('不能自动','不等于自动能'), ('没交过','没有交过'), ('只要有婚姻','有婚姻'),
    ('只要在当日','在当日'), ('只要比逐个','比逐个'), ('只要能给出一样','给出一样'),
    ('只要发生运输损毁','在运输途中受损'), ('只要没有把卡','在没有出售银行卡'),
    ('门诊能报多少','门诊报销金额'), ('能赔多少','赔款数额'), ('能算多少','算款数额'),
     ('别家','其他家'), ('一律执行','统一执行'),
    ('留好这个包装','保留这个包装'), ('一分都不用退','可以一分不退'),
    ('相应','相关'), ('符合要求的','符合条件的'), ('可能构成','或形成'),
    ('之前的针','前面的针'), ('可用原包装','可凭原包装'), ('也不算晚','也算按时'),
    ('可在三个月内办','有三个月时间办'), ('和过去没变','在原来的年龄档'),
    ('也不变','也一样'), ('达成一致即可','达成共识'), ('便符合要求','即可'),
    ('凭拆封记录就能','可光凭拆封记录'), ('带充电宝登机就行','就能带充电宝登机'),
    ('没超过七人就能','上限七人便'), 
]


def signature(s):
    s = unicodedata.normalize('NFKC', s)
    for a,b in EQUIV:
        s = s.replace(a,b)
    nums = [n for n in NUM.findall(s.replace('零售','销售')) if n not in ('一','两')]
    marks = [LOOK.get(m,'时界') for m in MARK.findall(s)]
    return nums, marks


def change(x):
    a,b = [''.join(z[j] for z in x['parts']) for j in (1,2)]
    u,v = signature(a), signature(b)
    risk = []
    if '达到该年龄' in a and '六十周岁' in a and '年满六十岁' in b and a.count('六十')+1==b.count('六十'):
        v = signature(b.replace('年满六十岁','达到该年龄'))
    if u[0]!=v[0]:
        risk.append('数字/单位')
    if u[1]!=v[1]:
        risk.append('条件/极性')
    for old,new in [('走基本医保','申请基本医保'),('符合条件的证书','合格有效'),('可能隔','有时隔'),
                    ('约定写进','事项写进'),('适用价款','主张价款'),('提交社保','办社保'),
                    ('相应','按情况'),('相应','酌情'),('不等于','未必'),('只要走','我是在')]:
        if old in a and new in b:
            risk.append(old+'→'+new)
    # 句内数字、标记顺序之外，再核对否定和情态词是否跨句移动。
    if a.count('。')==b.count('。') and not risk:
        if any(signature(l)!=signature(r) for l,r in zip(a.split('。'),b.split('。')) if '达到该年龄' not in l):
            risk.append('跨句范围')
    changed = [(l,r) for l,r in zip(re.split('[。！？]',a),re.split('[。！？]',b)) if l!=r]
    return dict(raw_numbers=[NUM.findall(z) for z in (a,b)], fragment='；'.join(l+' → '+r for l,r in changed) if risk else '',
                choice=None if risk else 'stable', question_id=x['qid'], page_ids=x['pages'],
                truth=x['truth'], before=u, after=v, reason='；'.join(risk),
                diff=['%s → %s'%(l or '∅',r or '∅') for op,l,r in x['parts'] if op!='equal'])


# 每题必须同时覆盖题干场景和答案要件；不把日期、网页标题或同域其他页面当作条款。
KEYS = {
'W001':'非绑定 1万元 消费 缴费 取现', 'W012':'不良 终止 5年 删除',
'W015':'盗刷 扩大 支持', 'W016':'受理 10日 贷款', 'W024':'私募 24小时 解除 全部',
'W025':'人身险 15日 犹豫期', 'W026':'常住 65岁 健康管理', 'W030':'可待因 18岁 禁用',
'W031':'尼美舒利 12岁 禁用', 'W038':'HPV 2剂 双价 6个月', 'W041':'梗阻 鼓励 咳嗽',
'W043':'暴露 冲洗 15分钟', 'W045':'急诊 视同 备案', 'W050':'清开灵注射剂 孕妇 禁用',
'W061':'保价 约定 赔偿', 'W068':'十倍 不足 1000元', 'W070':'异地 申领 指纹 拍照',
'W073':'企业职工退休一件事 企业办件 办件进度', 'W086':'承运人 免费 行李',
'W087':'备用 托运 随身 短路', 'W088':'批准 2块 随身', 'W089':'运输总条件 补偿 标准 方式',
'W097':'主要部件 三包 两年', 'W100':'公示 减少收费',
}


def evidence(x,s):
    q = x['id']
    check(s['official_source_url']==x['official_source_url'],q)
    raw = s.get('excerpt_300chars','') if s['fetch_ok'] else ''
    body = re.sub(r'\s+','',raw)
    terms = KEYS[q].split()
    check(all(w in x['question_text']+x['official_answer'] for w in terms),q+' 关键词漂移')
    missing = [w for w in terms if not re.search((r'(?<!\d)' if w[0].isdigit() else '')+re.escape(w), body)]
    # 对实际命中的结论再校验谓词、对象与数值的相邻关系。
    pattern = {'W050':r'清开灵注射剂禁用于[^。]{0,20}孕妇',
               'W097':r'台式微型机[^。]{0,20}主要部件三包有效期[^。]{0,10}？两年。'}.get(q)
    hit = re.search(pattern,body) if pattern else re.search(re.escape(x['official_answer']),body)
    if hit and re.search('并非|不是|不应|误区',body[max(0,hit.start()-6):hit.start()]):
        hit = None
    yes = not missing and bool(hit)
    status = s.get('http_status')
    why = ('缺有效快照 '+('200 但内容无效' if status==200 else str(status or 'TLS 失败')) if not raw
           else '摘录缺 '+ '、'.join(missing) if missing else hit.group() if yes else '核结论关系')
    return dict(choice='pass' if yes else None, reason=why, keywords=terms, missing=missing,
                question=x['question_text'], answer=x['official_answer'], url=s['official_source_url'],
                sha256=s.get('content_sha256'), excerpt=raw)


def build():
    check(hashlib.sha256(FILES[6].read_bytes()).hexdigest() ==
          '89191c2e33f0f31ba138473dfb6e140be8780a57f2ea410922ea52d8ed94b648',
          '语料有变化，需重新审核局部等价规则')
    ds,cs,qs = domains(),changes(),questions()
    check(len(table(PROBE))==len(ds)==120 and len(cs)==112 and len(qs)==24,'输入数量')
    ss = {x['question_id']:x for x in lines(SNAP)}
    for x in lines(RETRY):
        q=x['question_id']
        check(ss[q]['official_source_url']==x['official_source_url'],q)
        if (not ss[q]['fetch_ok'] or x['fetch_ok']) and x['fetched_at']>=ss[q]['fetched_at']:
            ss[q]=x
    valid={x['official_source_url'] for x in ss.values() if x['fetch_ok'] and x.get('excerpt_300chars')}
    check(len(ss)==100 and len(valid)==41 and len({x['official_source_url'] for x in ss.values()})==47,'快照变化')
    check(sum(len(x['pages']) for x in cs)==313 and sum(not x['extra'] for x in qs)==22,'分组变化')
    check(all(x['probe'] for x in ds),'探测缺项')
    d={x['id']:domain(x) for x in ds}
    c={x['id']:change(x) for x in cs}
    q={x['id']:evidence(x,ss[x['id']]) for x in qs}
    check((len(d),len(c),len(q))==(120,112,24) and sum(x['ok'] for x in d.values())==60,'重复或探测变化')
    check(sum(bool(x['excerpt']) for x in q.values())==18,'题目有效摘录变化')
    _, manual = recovery(ROOT)
    for k in manual.keys() & q.keys():
        q[k].update(manual[k], choice='pass', missing=[], evidence_source=SOURCE)
    return dict(manual_verified=sorted(manual), preview_only=True, sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES},
                domains=d,changes=c,questions=q)


def render(data):
    d,c,q = [data[k] for k in ('domains','changes','questions')]
    pending = lambda rows: {k:x for k,x in rows.items() if x['choice'] is None}
    pd,pc,pq = map(pending,(d,c,q))
    groups = {}
    for k,x in pd.items():
        groups.setdefault(x['reason'],[]).append(k+' ('+x['proposed']+')')
    links = {}
    for k,x in sorted(pq.items()):
        links.setdefault(x['url'],[]).append((k,x))
    n,m,l = len(pd),len(pc),len(pq)
    out = ['# Winter100｜人工拍板卡','',
           f'**只看 {n+m+l} 项**：域名 {n} 个、改写 {m} 篇、题目 {l} 道（合并为 {len(links)} 个出处）。其余 {256-n-m-l} 项建议批量通过。','',
           '|预审|总数|建议通过|待拍板|','|---|---:|---:|---:|',
           f'|域名 · v2 可达 60|120|{120-n}|{n}|',
           f'|改写 · 313 条页面记录去重|112|{112-m}|{m}|',
           f'|题目 · 22 + 民航 3 − 重复 W088|24|{24-l}|{l}|','',
           '- [ ] 同意[预填建议](audit_decisions/pre_audited_decisions.json)中的非空决定。空值须人工定；不写回工作台。','',
           '## 1　域名｜保留括号内等级，还是改级或排除？','',
           '按候选表原级建议，不将医院 B 升 A。403/412/417/418 等可能是访问限制；超时、握手失败不证明主体，也不单独降级。A 只适用于本机构一手规则。','']
    for reason,items in groups.items():
        out.append('- [ ] '+reason+'：'+'、'.join(items))
    out += ['','## 2　改写｜左原文 → 右改写，是否保留原断言？','',
            '仅核极性与适用范围，不把原本的错误断言改成正确答案。短码为原文 SHA-256 前六位。','']
    for k,x in pc.items():
        out.append(f"- [ ] **{k[:4]}** · {k[5:11]}｜{x['fragment']}")
    verified = set(data['manual_verified'])
    out += ['','## 3　题目｜核对剩余出处','',
            '脚本摘录覆盖本组 18 题。摘录未命中不等于原文不支持。','',
            f'**已由官方原文核实**（[逐题记录](../{SOURCE})）：'+'、'.join(sorted(verified))+'。','',
            f'其中 {len(verified & q.keys())} 题在本组，建议通过；其余不扩充原预审队列。原题库复核标记仍由负责人决定。','',
            *[f"- [{k}](<{q[k]['url']}>) · {q[k]['reason']}" for k in sorted(verified & q.keys())], '',
            '**脚本摘录建议通过**：'+'；'.join(k+'「'+x['reason']+'」' for k,x in q.items() if x['choice'] and k not in verified)+'。','',
            '**待人工核对**（同址合并，逐题决定）','']
    for url,items in sorted(links.items(),key=lambda pair:bool(pair[1][0][1]['excerpt'])):
        label=' / '.join(k for k,x in items)
        why='；'.join(dict.fromkeys(x['reason'] for k,x in items))
        target='；'.join(x['answer'] for k,x in items)
        out.append(f'- [ ] [{label}](<{url}>) · {why}｜{target}')
    return '\n'.join(out)+'\n'


def main():
    import subprocess
    check(subprocess.check_output(['git','branch','--show-current'],cwd=HERE,text=True).strip()
          =='exp/winter100-dev','分支不符')
    data=build()
    page=render(data)
    check(not OUT.parent.is_symlink() and OUT.parent.resolve().parent==HERE,'目录异常')
    OUT.parent.mkdir(exist_ok=True)
    for path,body in ((OUT,json.dumps(data,ensure_ascii=False,indent=2)+'\n'),(CARD,page)):
        raw=body.encode()
        if path.exists():
            check(not path.is_symlink() and path.read_bytes()==raw,'已有不同文件：'+str(path))
        else:
            with path.open('xb') as f:
                f.write(raw)
        b=path.read_bytes()
        check(b==raw,path)
        print(path.relative_to(HERE),len(b),hashlib.sha256(b).hexdigest(),b.decode().splitlines()[0])
    print(page.splitlines()[2])


if __name__=='__main__':
    main()


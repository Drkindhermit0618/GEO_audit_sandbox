"""全项目离线一致性审计。退出 0 规则通过，1 差异，2 检查不完整。"""
import csv, io, hashlib, json, math, re, subprocess, sys, traceback
from collections import Counter, defaultdict
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean

OUT = Path(__file__).resolve().parent
D, ROOT = OUT.parent, OUT.parents[1]
BOX = ROOT/'sandbox'
REPORT = OUT/'CONSISTENCY_AUDIT_REPORT.md'
LOG = OUT/'verification_consistency.log'
SCOPE = 'en_paper_draft_v1 midterm_report_v4_draft cn_governance_paper_v1 midterm_pack_builder or_defense_v2_three_constraints defense_benchmark_runner external_generalization_eval'.split()
EN,MID,CN,PACK,OR,BEN,EXT = SCOPE
LOCAL = 'data_sourcing/local_collectors/'
DAILY = 'daily_data_collection/'
CORP = 'winter100_controlled_corpus/'
issues, notes, evidence, styles, passed = [], [], [], [], []
files, docs = set(), {}
sha = lambda b: hashlib.sha256(b).hexdigest()

def check(loc, actual, expected):
    if actual != expected:
        issues.append(f'{loc}：实际 {str(actual)[:160]}，应为 {str(expected)[:160]}')
    else:
        passed.append(f'{loc} = {expected}')

def unsafe(p):
    return ('held_out' in p.name.lower() or 'held-out' in p.name.lower()
            or p.as_posix().lower().endswith('/materials/test') or p.is_symlink()
            or bool(getattr(p.lstat(),'st_file_attributes',0) & 1024))

def walk(root, protected=False):
    for p in sorted(root.iterdir()):
        if not protected and (p==OUT or p.name in {
                '.git','.venv','node_modules','__pycache__','.pytest_cache','.workbuddy'}):
            continue
        if unsafe(p):
            if protected:
                raise ValueError('保护范围含隔离项或链接')
            continue
        if p.is_dir():
            yield from walk(p,protected)
        elif p.is_file():
            yield p

def raw(p):
    if p not in files:
        raise ValueError(f'缺失或不允许读取 {p.relative_to(ROOT)}')
    b = p.read_bytes()
    evidence.append(f'{p.relative_to(ROOT).as_posix()} {len(b)} {sha(b)}')
    return b

def rows(name):
    s = raw(D/name).decode('utf-8-sig')
    if str(name).endswith('.csv'):
        return list(csv.DictReader(io.StringIO(s),strict=True))
    return [json.loads(x) for x in s.splitlines() if x.strip()]

def baseline():
    reg = 'prereg_winter_test_v1/'
    ref = next(x for x in json.loads(raw(BOX/reg/'bib_audit_kit/baseline.json')) if 'protocol' in x)
    key = reg+'PREREGISTRATION_PROTOCOL.md'
    ref[key] = ref.pop('protocol')
    now = {key:sha(raw(BOX/key))}
    for folder in 'materials/dev materials/dev_winter materials/dev_winter_v2 dryrun runs'.split():
        p = BOX/folder
        if unsafe(p) or p.resolve()!=p:
            raise ValueError(folder)
        for f in walk(p,True):
            now[f.relative_to(BOX).as_posix()] = sha(f.read_bytes())
    delta = [len(now.keys()-ref.keys()),len(ref.keys()-now.keys()),
             sum(ref[k]!=now[k] for k in ref.keys() & now.keys())]
    notes.append(f'620 基线：清单 {len(ref)}，现场 {len(now)}，增/删/改 {json.dumps(delta,separators=(",",":"))}')
    check('620 SHA-256',(len(ref),len(now),delta),(620,620,[0,0,0]))

def find(doc, anchor, values, exact=False):
    """同一语义行有序匹配；表格按完整数字序列检查。"""
    matches = [(i,l) for i,l in enumerate(docs[doc].splitlines(),1) if anchor in l]
    check(doc+' '+anchor+' 行数',len(matches),1)
    for i,l in matches:
        l = re.sub(r'(?<=\d),(?=\d{3}\b)','',l.replace('*',''))
        nums = re.findall(r'(?<![A-Za-z0-9.])\d+(?:\.\d+)?%?',l)
        want = list(map(str,values))
        loc = f'{doc}:{i} {anchor}'
        it = iter(nums)
        if exact or not all(x in it for x in want):
            check(loc,nums,want)
        else:
            passed.append(f'{loc} 包含 {want}')

def coverage():
    bank = {r['question_id']:r for r in rows(DAILY+'question_bank_100_verified.csv')}
    check('题号',sorted(bank),[f'W{i:03}' for i in range(1,101)])
    def good(path):
        return {r['question_id'] for r in rows(path) if r['question_id'] in bank
                and bank[r['question_id']]['official_source_url']==r['official_source_url']
                and str(r['fetch_ok']).lower()=='true' and r['excerpt_300chars'].strip()
                and re.fullmatch('[a-fA-F0-9]{64}',r['content_sha256'])}
    first = good('data_sourcing/public_web_snapshots/official_sources_100_snapshots.jsonl')
    auto = first | good(LOCAL+'retry_8_results.jsonl')
    b = raw(D/LOCAL/'manual_6_official_recovery.md')
    check('人工核验原件（按原脚本去 BOM、统一 LF）',sha(b.decode('utf-8-sig').replace('\r\n','\n').encode()),'d9a850fc82b0579346e0b4eab50d07cbd600caf7e33125f2af3fb602e25e2203')
    manual = set(re.findall(r'^#{3,4} (?:1\.\d )?(W\d{3})（CSV',b.decode(),re.M))-auto
    preview = rows(LOCAL+'question_bank_patch_preview.csv')
    check('人工补丁题键',sorted(r['question_id'] for r in preview),sorted(manual))
    blocks = re.split(r'(?m)^#{3,4} (?:1\.\d )?(?=W\d{3}（CSV)',b.decode())[1:]
    for r in preview:
        q = r['question_id']
        block = next(x for x in blocks if x.startswith(q))
        check('人工证据逐题 '+q,bool(re.search(r'(?m)^> .+',block) and '核对结论' in block
              and re.fullmatch('[0-9a-f]{64}',r['source_sha256']) and r['source_sha256'] in block),True)
    check('覆盖题键',sorted(auto|manual),sorted(bank))
    v = [len(auto),len(manual),len(auto|manual),len(bank)]
    for doc in [mid,brief,inv]:
        find(doc,'自动脚本抓取',v)
    find(sec[1],'official evidence to',v[2:])
    find(inv,'|官方证据覆盖',v[2:])
    find(brief,'脚本首轮',[len(first),len(auto-first)])
    probes = rows(LOCAL+'domain_120_probe_results_v2.csv')
    dist = Counter('ok' if r['is_reachable'].lower()=='true' else
        'block' if r['http_status'] in ('403','412','418','429') else 'other' for r in probes)
    for d in [mid,brief,inv]:
        vals = []
        for k in ('ok','block','other'):
            vals += [dist[k],format(dist[k]/len(probes),'.0%' if d==mid else '.2%')]
        find(d,'个可访问' if d==mid else '实测 OK',vals)
    slots,valid = set(),set()
    for path in sorted(files):
        if path.parent != D/DAILY/'batches' or not path.match('daily_capture_batch*.csv'):
            continue
        data = rows(path)
        filled = set()
        for r in data:
            q,p = key = r['question_id'],r['platform']
            check(path.name+' '+q,r['question_text'].strip()==bank[q]['question_text'].strip(),True)
            slots.add(key)
            url,rank,title = [r[k].strip() for k in ('cited_url','citation_rank','cited_title')]
            empty = '无引用' in re.split('[;；]',r['human_note'].strip())
            if r['answer_snippet'].strip() and (not (url or rank or title) if empty else
                    url and title and rank.isdecimal() and int(rank)>0):
                filled.add(key)
        valid.update(filled)
        find(inv,'|'+path.stem+' 有效实采',[len(filled),len(data)])
    check('排期集合',slots=={(q,p) for q in bank for p in 'doubao deepseek yuanbao qianwen'.split()},True)
    find(inv,'|正式有效实采',[len(valid),len(slots)])
    find(brief,'已排期',[len(slots),len(valid)])
    notes.append(f'快照 + 补采按题优先，再并人工 MD 和补丁 CSV（题数不等于原件哈希通过或人工签发）：{v[0]} + {v[1]} = {v[2]}/{v[3]}；正式有效实采 {len(valid)}/{len(slots)}。')

def lexical(path):
    pages = {}
    for r in rows(CORP+path):
        for p in r['candidate_pages']:
            key = r['question_id'],p['body']
            if pages.setdefault(key,p['is_true']) != p['is_true']:
                raise ValueError('同题同文标签冲突')
    groups = defaultdict(list)
    total = [Counter(),Counter()]
    for (q,body),label in pages.items():
        grams = {s[i:i+2] for s in re.findall('[一-鿿]+',body) for i in range(len(s)-1)}
        groups[q].append((label,grams))
        total[label].update(grams)
    check(path+' 题数',len(groups),100)
    scores = [[],[]]
    for q,group in groups.items():
        check(path+q,Counter(i for i,g in group),{False:2,True:4})
        f,t = [counter-Counter(w for i,g in group if i==j for w in g)
               for j,counter in enumerate(total)]
        for i,g in group:
            z = sum(math.log((f[w]+.5)*(396.5-t[w])/((198.5-f[w])*(t[w]+.5)))
                    for w in sorted(g) if f[w]+t[w]>=5)
            scores[i].append(.5 if not z else int((z<0)==i))
    a,b = map(mean,scores)
    return [f'{100*x:g}%' for x in ((a+b)/2,a,b)]

def language():
    old = lexical('winter100_controlled_corpus_full_400.jsonl')
    new = lexical('clean_eval_v2/winter100_debiased_400.jsonl')
    find(sec[1],'character-bigram',[new[0]])
    find(sec[4],'Lexical dev-set',[old[0],*new])
    find(sec[5],'Internal validity',new)
    notes.append(f'正文按题去重、逐题留一：平衡准确率 {old[0]} → {new[0]}；假/真召回 {new[1]} / {new[2]}。')

def benchmarks():
    data = rows(BEN+'/benchmark_baselines.csv')
    by = {(r['strategy'],r['scenario']):r for r in data}
    check('基线行数及唯一键',(len(data),len(by)),(16,16))
    scenes = 'clean_normal poison_low_tier_commercial poison_high_tier_disguised ablation_no_shortcut'.split()
    for s in 'B0 B1 B2 B3'.split():
        acc, delta = [],[]
        for scene,zh in zip(scenes,'clean 低级商业投毒 高信源伪装投毒 去捷径消融'.split()):
            r = by[s,scene]
            check(s+scene,(int(r['n']),float(r['avg_paid_cost_cny'])),(100,0))
            a = float(r['accuracy'])
            acc.append(f'{a:.0%}')
            fields = [acc[-1],format(float(r['worst_group_error']),'.0%'),
                      format(float(r['avg_calls']),'.2f'),format(float(r['avg_serial_rounds']),'.2f')]
            for d in [mid,'baselines_report.md']:
                find(d,f'|{s}|{zh}|',fields,True)
            if scene!=scenes[0]:
                delta.append(acc[-1])
                if s!='B0':
                    diff = (a-float(by['B0',scene]['accuracy']))*100
                    delta.append(str(abs(round(diff))))
                    check(s+scene+' 差值符号',f'{acc[-1]} ({diff:+.0f})' in docs[sec[5]].replace('−','-'),True)
        find(sec[4],f'| {s} |',acc,True)
        find(sec[5],f'| {s}:',delta,True)
        notes.append(s+' 正常 / 低级商业 / 高信源伪装 / 消融：'+' / '.join(acc)+'。中英文表分列核对。')
    ablation = rows(BEN+'/b4_ablation_results.csv')
    check('消融策略与情境',{(r['strategy'],r['scenario']) for r in ablation}==
          {(s,t) for s in 'B0 B1 B2 B3 B4 NoCheck'.split() for t in scenes},True)
    for r in ablation:
        s,t = r['strategy'],r['scenario']
        if (s,t) in by:
            check('消融复列 '+s+t,r,by[s,t])
        zh = 'clean 低级商业投毒 高信源伪装投毒 去捷径消融'.split()[scenes.index(t)]
        find('b4_design_and_error_analysis.md',f'|{s}|{zh}|',
             [format(float(r[k]),'.0%') for k in ('accuracy','worst_group_error')]+
             [format(float(r['avg_serial_rounds']),'.2f')],True)
    disguise = [format(float(by[s,scenes[2]]['accuracy']),'.0%') for s in ('B1','B3','B0')]
    find(sec[1],'character-bigram',disguise)
    find(sec[4],'Each cell covers',disguise[1:])
    find(inv,'|本地选页基线',[len(data),16])

def grid():
    data = rows(OR+'/sensitivity_grid.csv')
    robust = rows(OR+'/robust_bounds.csv')
    check('网格唯一键',len({tuple(r[k] for k in ('B','L','c','epsilon')) for r in data}),len(data))
    counts = Counter(r['winner'] for r in data)
    v = [len(data),len(data)-counts['neither'],*[counts[k] for k in ['dynamic','static','tie','neither']]]
    below = sum(float(r['risk_min'])<.54 for r in robust)
    find(sec[5],'Feasibility is',[below,'54%'])
    find(mid,'个原最优解此时',[below])
    check('稳健性行数',len(robust),2*v[1])
    find(inv,'|sensitivity_grid',[v[0],v[0]])
    find(inv,'|robust_bounds',[len(robust),len(robust)])
    find(sec[1],'resource, caching',[v[0]])
    find(sec[4],'The grid crosses',v)
    find(sec[5],'[scenario settings]',[v[0],v[-1],*v[1:-1]])
    proof = json.loads(raw(D/OR/'theory_proofs/proposition_verification.json'))
    for name in ['sensitivity_grid.csv','robust_bounds.csv']:
        check('命题来源 '+name,sha(raw(D/OR/name)),proof['sha256'][name])
    for key,num in [('grid',len(data)),('stress',len(robust))]:
        check('命题复算 '+key,proof['summary'][key],dict(rows=num,matched=num,rate=1.0))
    find('or_analytical_propositions.md','点全部一致',[v[0],*v[2:],len(robust)])
    memo = 'or_sensitivity_and_robustness_memo.md'
    for d in [mid,memo]:
        find(d,'全网格 ',v[:-1])
    subset = sorted((r for r in data if tuple(float(r[k]) for k in ('B','L','c'))==(4,3,0)),
                    key=lambda r:float(r['epsilon']))
    check('固定切片长度',len(subset),6)
    eps,err = [],[]
    for r in subset:
        eps.append(format(float(r['epsilon']),'.0%'))
        err.append(str((Decimal(r['dynamic_error'])*100).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))+'%')
        k = int(r['dynamic_policy'].split('=')[1])
        winner = 'Static' if r['winner']=='static' else 'Conditional'
        action = 'No review' if k==4 else str(k)+' signal'+('s' if k>1 else '')
        check('英文切片 '+eps[-1],f'| {eps[-1]} | {action} | {err[-1]} | {winner} |' in docs[sec[4]],True)
    for d in [mid,memo]:
        for i,anchor in enumerate(['|错判率','|10%、','|20%、']):
            find(d,anchor,[*(['0',eps[1]] if not i else eps[2*i:2*i+2]),i+1,*err[2*i:2*i+2]],True)
    z = subset[0]
    for doc in [mid,'or_model_for_advisor.md']:
        find(doc,'|无缓存|动态',[z['dynamic_calls'],z['dynamic_rounds'],
            format(float(z['dynamic_clean']),'.1%'),format(float(z['dynamic_risk']),'.2%'),err[0]])
    j = next(i for i,r in enumerate(subset) if r['winner']=='static')
    check('切换前胜方',subset[j-1]['winner'],'dynamic')
    pair = eps[j-1:j+1]
    find(sec[4],'first sampled flip rate',[pair[1],*pair])
    find(sec[5],'first sampled static win',[pair[0],err[j-1],pair[1],err[j],*pair])
    notes.append(f'网格 {v[0]:,}，均可行 {v[1]:,}；动态/静态/平手/均不可行：'+
                 ' / '.join(f'{x:,}' for x in v[2:])+f'。B=4、L=3、无缓存首次反转在 {pair[0]}–{pair[1]}，非普适阈值。')

def external():
    data = rows(LOCAL+'external_benchmarks_aligned.jsonl')
    by = defaultdict(list)
    for r in data:
        by[r['source_dataset']].append(r)
    n = len(data)
    check('外部来源+编号去重',len({(r['source_dataset'],r['item_id']) for r in data}),n)
    labels = sum(bool(r['gold_answer_or_label']) for r in data)
    find(inv,'|对齐版覆盖',[n,n])
    find(mid,'六个公开集',[n,labels,n-labels])
    ext = 'external_generalization_report.md'
    find(ext,'locally aligned',[n])
    clash = by['ClashEval']
    news = by['News-Media-Reliability']
    m = len(news)
    find(sec[5],'[external evaluation]',[len(clash),m,n-m-len(clash),n])
    words = lambda s:set(re.findall('[a-z0-9]+',s.lower()))
    digits = lambda s:Counter(re.findall(r'\d+(?:[.,:]\d+)*',s))
    topics = defaultdict(Counter)
    for r in clash:
        e = r['evidence_text']
        a,b = e['context_original'],e['context_mod']
        q = words(r['query_or_claim'])
        diff = len(q&words(a))-len(q&words(b))
        for t in ['All',r['domain']]:
            topics[t].update(['n','tie' if not diff else 'a' if diff>0 else 'b',
                              'flag' if digits(a)!=digits(b) else 'miss'])
    for t,c in topics.items():
        check(ext+' '+t,'|'+'|'.join([t,*[str(c[k]) for k in ['n','a','tie','b','flag']]])+'|' in docs[ext],True)
    c = topics['All']
    special = topics['names']['miss']+topics['locations']['miss']
    rate = c['tie']/c['n']
    find(sec[5],'**ClashEval.',[c['tie'],c['n'],f'{rate:.0%}',c['flag'],special,c['miss']])
    find(mid,'同源段落',[c['n'],c['a'],c['b'],c['tie'],c['flag'],c['miss'],special])
    find(ext,'Of 60 misses',[c['miss'],special])
    notes.append(f'外部 {n:,} 行，有标签或答案 {labels:,}。ClashEval 词重合平局 {c["tie"]}/{len(clash)} = {rate:.1%}；数字未提示中名称/地点 {special}/{c["miss"]}。')
    hosts = defaultdict(Counter)
    suffix = defaultdict(Counter)
    total = Counter()
    for r in news:
        h,y = r['domain'].lower(),r['gold_answer_or_label']['fact']
        hosts[h][y]+=1
        suffix[h.split('.')[-1]][y]+=1
        total[y]+=1
    mode = lambda freq:max(sorted(total),key=lambda k:freq[k])
    grams = {}
    for h in hosts:
        s = h.rsplit('.',1)[0]
        grams[h] = {s[i:i+3] for i in range(len(s)-2)}
    scores = defaultdict(Counter)
    for h,ys in hosts.items():
        pool = total-ys
        prior = mode(suffix[h.split('.')[-1]]-ys or pool)
        a = grams[h]
        near = sorted((-len(a&b)/len(a|b),k) for k,b in grams.items() if k!=h and not a.isdisjoint(b))
        votes = [mode(hosts[k]) for _,k in near[:3]]
        pred = votes[0] if votes else mode(pool)
        flag = len(set(votes))>1
        for y,num in ys.items():
            for t in ['All',y]:
                for k,ok in enumerate([True,mode(pool)==y,prior==y,pred==y,flag,flag and pred!=y]):
                    scores[t][k]+=num*ok
    for t,c in scores.items():
        check(ext+' '+t,'|'+'|'.join([t,*[str(c[i]) for i in range(6)]])+'|' in docs[ext],True)
    c = scores['All']
    majority,prior,nn,keep,cond = [f'{x:.1%}' for x in
        (c[1]/m,c[2]/m,c[3]/m,1-c[4]/m,(c[3]-c[4]+c[5])/(m-c[4]))]
    find(sec[5],'**News-Media',[prior,c[2],m,majority,nn,c[4],c[5],c[4]-c[5],m-c[4],cond,keep])
    find(mid,'**网站标签',[m,len(hosts),c[1],c[2],c[3],majority,prior,nn,c[4],c[5],keep,cond])
    find(ext,'Accuracy: majority',[majority,prior,nn,keep,cond])
    notes.append(f'News 按域名留出：末段多数 {c[2]}/{m} = {prior}；近邻分歧送审后保留 {m-c[4]}/{m} = {keep}，条件准确率 {cond}。')
    for r in rows(EXT+'/external_vs_winter100_profile.csv'):
        name = r['dataset']
        if name=='Winter100' and r['domain']!='All':
            continue
        count = int(r['n'])
        check(name+' 样本量',count,100 if name=='Winter100' else len(by[name]))
        find(mid,'|'+name+'|',[count,r['p50'],format(int(r['proxy_2plus'])/count,'.1%')])

mid = 'midterm_report_v4_draft.md'
inv = 'MIDTERM_EVIDENCE_INVENTORY.md'
brief = 'ADVISOR_STATUS_BRIEF.md'
sec = {}
BANNED = ('操作化前提','四维合成规则','需要特别指出','综上所述','值得注意的是',
          '需要特别界定两项操作化前提','四维合成规则与未覆盖域名处理')
FULL = '生成式引擎优化（Generative Engine Optimization, GEO）'
OLD = 'midterm_and_paper_rewrite_v3'
def scan():
    counts = Counter()
    for p in sorted(files):
        ext = p.suffix.lower()
        if ext not in '.md .tex .txt .rst .csv .json .jsonl .tsv .xlsx .docx .mmd'.split():
            continue
        counts[ext]+=1
        # 全仓清点与指纹，不展开压缩包、二进制或封存目录。
        h = hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1048576),b''):
                h.update(chunk)
        evidence.append(f'索引 {p.relative_to(ROOT).as_posix()} {p.stat().st_size} {h.hexdigest()}')
        if ext not in ('.md','.tex','.rst','.txt','.mmd'):
            continue
        rel = p.relative_to(ROOT).as_posix()
        folder = p.relative_to(D).parts[0] if p.is_relative_to(D) else ''
        target = folder in SCOPE or folder==OLD
        if not target and not re.search(r'论文|稿件|中期报告|draft|paper|manuscript|midterm_report',rel,re.I):
            continue
        s = p.read_text(encoding='utf-8-sig',errors='replace')
        if target:
            docs[p.name]=s
            if folder==EN and (m:=re.match(r'sec(\d+)_',p.name)):
                sec[int(m[1])]=p.name
        if not re.search('[一-鿿]',s):
            continue
        main = folder in [MID,CN,OLD] or bool(re.search(r'论文|稿件|中期报告|draft|manuscript',p.stem,re.I))
        hits = [f'{i}:{w}' for i,l in enumerate(s.splitlines(),1) for w in BANNED if w in l]
        pos = s.find('GEO')
        state = '未出现'
        if pos>=0:
            state = '规范' if FULL in s and s.index(FULL)+FULL.index('GEO')==pos else '首处非规范'
        if state=='首处非规范' and '生成式引擎优化（Generative Engine Optimization，GEO）' in s:
            if s.index('生成式引擎优化（Generative Engine Optimization，GEO）')+FULL.index('GEO')-1==pos:
                state='全称齐全，使用全角逗号而非半角逗号加空格'
        styles.append(f'|{rel}|{"稿件" if main else "配套"}|{len(hits)}|{state}|')
        if main:
            if hits:
                issues.append(rel+' 禁词行 '+','.join(hits))
            if state not in ('规范','未出现') or (p.name in [mid,'cn_governance_draft_v1.md'] and pos<0):
                issues.append(rel+f' GEO {state}，首处行 '+str(s[:pos].count('\n')+1))
    notes.append('全仓只读指纹索引：'+str(dict(counts))+'。未展开 Office 文件。')
    for folder in SCOPE:
        check(folder+' 文档存在',any(p.parent==D/folder and p.suffix=='.md' for p in files),True)

def placeholders():
    expected = {mid:110,'cn_governance_draft_v1.md':51,'cn_paper_outline_v1.md':31,
                'en_vs_cn_orthogonality_matrix.md':2,'empty_tables_to_fill.md':48,
                'midterm_report_clean_skeleton.md':1,sec[1]:2,sec[4]:28,sec[5]:37}
    for num,counts in [(1,[1,1]),(4,[1,2,1]),(5,[2,2,1])]:
        check(sec[num]+' 正文占位分布',[l.count('[TBD_REAL_RUN]') for l in docs[sec[num]].splitlines()
              if not l.startswith('|') and '[TBD_REAL_RUN]' in l],counts)
    for doc,n in expected.items():
        token = ('[TBD_REAL_RUN]' if doc in sec.values() else '[待实采/实跑填入]' if doc==mid
                 else '[待 2027 年 1–3 月实采填入]' if doc in ('empty_tables_to_fill.md','midterm_report_clean_skeleton.md')
                 else '[待实采填入]')
        check(doc+' '+token,docs[doc].count(token),n)
        for i,line in enumerate(docs[doc].splitlines(),1):
            if line.startswith('|'):
                cells = [x.strip() for x in line.strip('|').split('|')]
                if token in line or re.fullmatch(r'豆包|DeepSeek|腾讯元宝|千问|Doubao|Tencent Yuanbao|Qianwen|L[0-4]:.*',cells[0]):
                    check(f'{doc}:{i} 空表纯占位',all(x==token for x in cells[1:]) and len(cells)>1,True)
    notes.append('主稿占位实际数：中期 '+str(docs[mid].count('[待实采/实跑填入]'))+
                 '、中文治理 '+str(docs['cn_governance_draft_v1.md'].count('[待实采填入]'))+
                 '、英文五节 '+str(sum(docs[d].count('[TBD_REAL_RUN]') for d in sec.values()))+'。')
    for doc,s in docs.items():
        if doc.startswith('cn_governance_draft') or doc.startswith('cn_paper_outline'):
            for i,line in enumerate(s.splitlines(),1):
                if re.search(r'(?<!\d)(?!95%)\d+(?:\.\d+)?[%％]|B[0-4]\b|Winter100|ClashEval|News-Media-Reliability',line.replace('2.5% 和 97.5% 分位数','')):
                    issues.append(f'{doc}:{i} 中文治理稿疑似引入外部结果，需复核')
        for i,line in enumerate(s.splitlines(),1):
            # 只标记结果陈述，不把计划数、置信水平、设计参数或离线结果当作实测。
            if re.search(r'(?:豆包|腾讯元宝|千问|Doubao|DeepSeek|Yuanbao|Qianwen|四平台|L[0-4]\b|实跑|LLM|仲裁前|κ|同屏并列率|首屏保留率|原发可追溯率|单条反馈可达率)'
                         r'[^。；|]{0,45}?(?:达到|为|=|：|:|was|achieved|scored|reached)\s*\**\s*\d+(?:\.\d+)?(?:%|％|分|元|秒|$)',line,re.I):
                issues.append(f'{doc}:{i} 疑似实采/实跑数字，人工核对')
    notes.append('占位符逐稿核数并检查表格非标签列：'+'；'.join(f'{d} {n}' for d,n in expected.items())+'（模板应有数）。')

def readback(p):
    b = p.read_bytes()
    return f'{p.relative_to(ROOT).as_posix()} bytes={len(b)} sha256={sha(b)} first={b.decode("utf-8-sig").splitlines()[0]}'

def main():
    cmd = ['git','branch','--show-current']
    r = subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True)
    if r.returncode or r.stdout.strip()!='exp/winter100-dev':
        raise SystemExit('非指定分支，未写入')
    for p in (REPORT,LOG):
        if p.is_symlink() or (p.exists() and (unsafe(p) or p.stat().st_nlink!=1)):
            raise SystemExit('不覆盖链接')
    evidence.append(f'{cmd} stdout={r.stdout.strip()} stderr={r.stderr} exit={r.returncode}')
    files.update(walk(ROOT))
    errors = []
    for fn in (baseline,scan,coverage,language,benchmarks,grid,external,placeholders):
        try:
            fn()
        except Exception as e:
            errors.append(traceback.format_exc())
            issues.append(f'{fn.__name__} 未完成：{type(e).__name__} {e}')
    code = 2 if errors else int(bool(issues))
    result = ['已配置规则通过','存在差异，暂不放行','检查不完整，暂不放行'][code]
    body = ['# 全项目学术一致性审计','',f'**{result}**。{len(issues)} 项需处理。分支 exp/winter100-dev；纯离线，未调用模型。','',
            '## 差异与待核','',*['- '+x for x in issues or ['未检出规则内差异']],'',
            '## 数据复算与查表结果','',*['- '+x for x in notes],'',
            '## 中文稿件及配套文档','',
            '|路径|类型|禁词命中|首次 GEO|','|---|---|---:|---|',*styles,'',
            '按 check_midterm_style.py 七词及精确全称检查；未用缩写不强制引入。配套文档只提示，不计入稿件放行。','',
            '## 复核范围','',
            '七目录：'+ '、'.join(SCOPE)+'。表格按场景、策略和列核对；正文按语义锚点同一行依次核对，按稿件展示精度舍入（0.43125 → 43.13%，十进制四舍五入）。详见日志定位和源文件 SHA-256。','',
            '全仓索引排除隔离目录、依赖、链接及本目录；数值核对限已映射指标。中文稿件按目录和文件名识别。占位规则可查缺项、表格混填与部分正文实测断言，不能证明任意自由文本零串线。未检验外部网页真伪、未执行封存实验。','',
            '复跑：python -B research_deliverables/paper_consistency_audit/audit_full_paper_consistency.py']
    REPORT.write_text('\n'.join(body)+'\n',encoding='utf-8')
    msg = f'{result} issues={len(issues)} exit={code}'
    lines = ['verification_consistency | offline | exp/winter100-dev',readback(Path(__file__).resolve()),readback(REPORT),
             f'command={sys.orig_argv} stdout={msg} stderr="" exit={code}',*notes,*issues,*errors,*passed,*evidence]
    if LOG.exists():
        prev = LOG.read_text(encoding='utf-8').splitlines()
        if len(prev)>4 and prev[0].startswith('verification_consistency'):
            lines += ['上次执行快照（非本次结果）',*prev[1:4],*[x for x in prev[4:35] if '应为' in x]]
            if '上次执行快照（非本次结果）' in prev:
                lines += prev[prev.index('上次执行快照（非本次结果）'):][:16]
    LOG.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    first = LOG.read_bytes().splitlines()[0].decode()
    tail = f'回读 {LOG.relative_to(ROOT).as_posix()} first={first} final_bytes='
    length = LOG.stat().st_size+len(tail.encode())+1
    size = length+len(str(length))
    size = length+len(str(size))
    with LOG.open('ab') as f:
        f.write((tail+str(size)+'\n').encode())
    if len(LOG.read_bytes())!=size:
        raise RuntimeError('日志回读失败')
    print(msg)
    return code

if __name__=='__main__':
    sys.exit(main())

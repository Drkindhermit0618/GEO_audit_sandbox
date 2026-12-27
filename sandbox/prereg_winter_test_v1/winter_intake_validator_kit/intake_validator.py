"""只读入口检查；输出不回显任何单元格。"""
import guard
import csv, datetime, io, json, re, unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

SCOPE = 'PRE_COLLECTION_INTAKE / SYNTHETIC_REHEARSAL'
NOTICE = ('A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026。'
          '豆包、DeepSeek、腾讯元宝、千问四平台 2,160 条引用与 Winter100 100 题均为寒假待采入口；'
          '当前仅使用刻意构造的合成样例演练，不含任何真实采集数据。')
PLATFORMS = ('豆包','DeepSeek','腾讯元宝','千问')
FIX = dict(
    encoding_or_bom_defect='请另存为无 BOM 的 UTF-8，清除零宽字符后核对表头。',
    excel_mangled_id='将编号列设为文本，从原表恢复 Q001 / W001 和两位槽号 01，勿猜补。',
    duplicate_or_cross_paste='逐平台核对原始答案与链接，去重或确认相同来源后再交。',
    missing_provenance_stamp='补齐有效日期 YYYY-MM-DD、指定平台和版本或模式。',
    invalid_grade_or_u_abuse='只填 A/B/C/D/U；未覆盖填 U 并写明理由，不要硬塞 C/D。',
    unnormalized_domain_or_leak='只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。',
    blind_leakage_marker='从盲标副本移除平台、原评级、置信度和提示身份的字段或文字。',
    pii_or_secret_detected='停止流转，删除联系方式和密钥，若密钥真实请立即撤销。',
    malformed_input='按模板补齐列和值；JSONL 每行一个对象，编号用字符串，检查重复列和链接。')
WARN = {'duplicate_or_cross_paste','unnormalized_domain_or_leak'}
PRIVATE = re.compile(r'1[3-9](?:[ -]?\d){9}|[\w.+-]+@[\w.-]+\.\w+|sk-[\w.-]{12,}',re.I)
ANCHOR = re.compile(r'platform|original[ _-]*grade|ai[ _-]*confidence|secret-|平台|原评级|置信度|豆包|deepseek|腾讯元宝|千问',re.I)

def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError
    return dict(pairs)

def audit(data, fmt, kind):
    if fmt not in ('csv','jsonl') or kind not in ('citation','winter100','blind'):
        raise ValueError('csv/jsonl; citation/winter100/blind')
    issues=set()
    def flag(n, code, hard=None):
        reject=code not in WARN if hard is None else hard
        issues.add((n,code,'REJECT' if reject else 'QUARANTINE'))
    def inspect(n,s):
        s=unicodedata.normalize('NFKC',s)
        cleaned=re.sub(r'[\u034f\ufe00-\ufe0f]','',''.join(c for c in s if unicodedata.category(c)!='Cf'))
        if cleaned!=s or '\ufffd' in s or '\0' in s:
            flag(n,'encoding_or_bom_defect')
        if PRIVATE.search(cleaned):
            flag(n,'pii_or_secret_detected')
        if (kind=='blind' or kind=='winter100') and ANCHOR.search(cleaned):
            flag(n,'blind_leakage_marker')
    raw=data.decode('utf8','replace')
    for n,line in enumerate(io.StringIO(raw,newline=None),1):
        inspect(n,line)
    raw=raw.removeprefix('\ufeff')
    def rows():
        if fmt=='jsonl':
            for n,line in enumerate(raw.split('\n'),1):
                if not line.strip():
                    continue
                try:
                    obj=json.loads(line,object_pairs_hook=unique)
                    if not isinstance(obj,dict):
                        raise ValueError
                    inspect(n,json.dumps(obj,ensure_ascii=False))
                    yield n,obj
                except (ValueError,RecursionError):
                    flag(n,'malformed_input')
        else:
            reader=csv.reader(io.StringIO(raw,newline=''),strict=True)
            try:
                heads=next(reader,[])
                if len(set(heads))!=len(heads) or not all(heads):
                    flag(1,'malformed_input')
                while True:
                    n=reader.line_num+1
                    row=next(reader,None)
                    if row is None:
                        break
                    if len(row)!=len(heads):
                        flag(n,'malformed_input')
                    yield n,dict(zip(heads,row))
            except csv.Error:
                flag(max(reader.line_num,1),'malformed_input')
    keys=defaultdict(list)
    domains=defaultdict(list)
    answers=defaultdict(list)
    links=defaultdict(list)
    count=0
    for n,obj in rows():
        count+=1
        if any(not isinstance(v,str) for v in obj.values()):
            flag(n,'malformed_input')
        def val(k):
            return obj.get(k) if isinstance(obj.get(k),str) else ''
        q=val('query_id') or val('id')
        citation=kind=='citation'
        if not re.fullmatch('Q[0-9]{3}' if citation else 'W(?:0[0-9]{2}|100)',q) or q.endswith('000'):
            flag(n,'excel_mangled_id')
        if 'id' in obj and 'query_id' in obj and val('id')!=val('query_id'):
            flag(n,'malformed_input')
        if citation and any(ANCHOR.search(k) or ANCHOR.search(val(k)) for k in obj if k not in ('platform','answer','url','domain','mode','version','capture_date','grade','u_reason','query_id','citation_slot')):
            flag(n,'blind_leakage_marker')
        if citation:
            p,slot=val('platform'),val('citation_slot')
            if not re.fullmatch(r'(?!00)[0-9]{2}',slot):
                flag(n,'excel_mangled_id')
            keys[q,p,slot].append(n)
            date=val('capture_date')
            try:
                if not re.fullmatch(r'\d{4}-\d\d-\d\d',date):
                    raise ValueError
                datetime.date.fromisoformat(date)
            except ValueError:
                flag(n,'missing_provenance_stamp')
            if p not in PLATFORMS or not (val('mode').strip() or val('version').strip()):
                flag(n,'missing_provenance_stamp')
            answer=val('answer').strip()
            url=val('url').strip()
            try:
                parsed=urlsplit(url)
                if parsed.scheme not in ('http','https') or not parsed.hostname or not answer:
                    raise ValueError
                host=parsed.hostname.rstrip('.')
            except ValueError:
                flag(n,'malformed_input')
                host=''
            if answer:
                answers[q,answer].append((p,n))
            links[q,p].append((slot,url,n))
        else:
            keys[q].append(n)
            if not val('question').strip():
                flag(n,'malformed_input')
        if citation or 'grade' in obj or 'u_reason' in obj:
            g=val('grade')
            if g not in ('A','B','C','D','U') or (g=='U' and not val('u_reason').strip()):
                flag(n,'invalid_grade_or_u_abuse')
        if citation or 'domain' in obj or 'partition' in obj:
            domain,part=val('domain'),val('partition')
            try:
                canon=urlsplit('//'+re.sub(r'^\w+://','',domain.strip())).hostname or ''
                canon=canon.rstrip('.').encode('idna').decode().lower()
            except ValueError:
                canon=''
            if not re.fullmatch(r'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]+',canon) or part not in ('train','calibration','holdout'):
                flag(n,'unnormalized_domain_or_leak',True)
            if domain!=canon or (citation and host!=canon):
                flag(n,'unnormalized_domain_or_leak')
            for name in {canon,host if citation else canon}-{''}:
                domains[name].append((part,n))
    if not count:
        flag(1,'malformed_input')
    for group in keys.values():
        if len(group)>1:
            for n in group:
                flag(n,'duplicate_or_cross_paste',True)
    for group in domains.values():
        if len({part for part,n in group})>1:
            for _,n in group:
                flag(n,'unnormalized_domain_or_leak',True)
    for (q,p),group in links.items():
        urls=tuple(sorted(url for slot,url,n in group))
        answers[q,urls].extend((p,n) for slot,url,n in group)
    for group in answers.values():
        if len({p for p,n in group})>1:
            for _,n in group:
                flag(n,'duplicate_or_cross_paste')
    issues={i for i in issues if i[2]=='REJECT' or (*i[:2],'REJECT') not in issues}
    verdict='REJECT' if any(i[2]=='REJECT' for i in issues) else 'QUARANTINE' if issues else 'PASS'
    return dict(scope=SCOPE,notice=NOTICE,kind=kind,rows=count,verdict=verdict,
                findings=[dict(line=n,code=c,severity=s,fix=FIX[c]) for n,c,s in sorted(issues)])

def validate(path,kind):
    path=Path(path)
    for candidate in (path.absolute(),):
        parts=[x.lower() for x in candidate.parts]
        if 'held_out' in parts or ('materials','test') in zip(parts,parts[1:]):
            raise ValueError('禁止读取封存路径')
    return audit(path.read_bytes(),path.suffix[1:].lower(),kind)

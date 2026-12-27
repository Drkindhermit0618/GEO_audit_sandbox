"""Audit the six pinned evidence formats, not illustrative rejected claims."""
from snapshot import HOME,BOX,sha,require,json
import isolation as g

CORE={'lesson5_briefing':'briefing','lesson5_figure_spec':'figure_spec',
      'lesson5_provenance':'provenance','claim_evidence_matrix':'claim_matrix',
      'winter_intake_validator':'intake_audit','outcome_downgrade':'downgrade'}
STANDARD='T/CAPT 026—2026'
MARK='SYNTHETIC_REHEARSAL / GRAND_FLEET_GATE_V2'
NOTICE='总绿灯仅代表 37 套寒假开跑前离线工具链与合成演练通过，不代表四平台 2,160 条引用或 Winter100 已采集，也不代表真实留出集实测。A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。'

def encode(obj,compact=False):
    kw=dict(separators=(',',':')) if compact else dict(indent=2)
    return (json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,**kw)+('' if compact else '\n')).encode()

def meta(b):
    return dict(bytes=len(b),sha256=sha(b))

def semantics(tag,m,x):
    scope=m.get('boundary',m.get('scope',''))
    require('SYNTHETIC_REHEARSAL' in scope.split(' / '),tag)
    records=x if tag=='downgrade' else list(x.values()) if tag=='intake_audit' else [x]
    require(records,tag)
    for r in records:
        require(r.get('boundary',r.get('scope'))==scope,tag)
        attribution=r.get('standard',r.get('notice',''))
        require('A/B/C/D' in attribution and '行业团体标准 '+STANDARD in attribution,tag)
        if tag=='downgrade': require('不是已观测到的真实实验结果' in r['notice'])
        if tag=='intake_audit': require('不含任何真实采集数据' in r['notice'])
    if tag=='claim_matrix':
        plan=x['evidence']['PLAN']
        require('尚未采集' in plan and '真实留出集没有实测结论' in plan)
        # Flagged sentences are negative controls, not conclusions.
        x={**x,'rows':[r for r in x['rows'] if not r['errors']]}
    if tag=='provenance': require('尚未采集' in x['plan'])
    if tag=='figure_spec': require(scope.startswith('EMPTY_FIGURE_SPEC_ONLY / '))
    if tag=='briefing': require(x['passed'] and all('预演' in c['offline_rehearsed'] for c in x['cards']))
    import re
    require(not re.search(r'(四平台|Winter100|真实留出集)[^。；"\n]{0,28}已(完成采集|采集|实测|验证)',encode([m,x]).decode()),tag)

def cross_kit_audit():
    pins=g.baseline()['parent']
    result={}
    for name,tag in CORE.items():
        folder=HOME/(name+'_kit')/'example/out'
        def read(file):
            p=folder/file
            h=pins[p.relative_to(BOX).as_posix()]
            b=g.check(p,HOME).read_bytes()
            require(sha(b)==h,file)
            return b
        raw=read(tag+'_manifest.json')
        m=json.loads(raw)
        digest=m.pop('self_sha256')
        require(sha(encode(m,tag=='claim_matrix'))==digest and m.get('bytes',len(raw))==len(raw),tag)
        files=m['files']
        summary=tag+('_scenarios' if tag=='downgrade' else '')+'_summary.json'
        for file,info in files.items():
            require(meta(read(file))==info,file)
        require(summary in files)
        semantics(tag,m,json.loads(read(summary)))
        result[name+'_kit']=digest
    return result

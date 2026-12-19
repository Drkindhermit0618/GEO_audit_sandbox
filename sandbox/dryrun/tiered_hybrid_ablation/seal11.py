"""Offline only. Run from sandbox with py -B."""
import hashlib, json, random, re, sys, tempfile, unicodedata
from collections import Counter
from pathlib import Path

assert __debug__
d = Path(__file__).resolve().parent
private = d/'private_blind_11s'
iso = 'tiered_robust_iso'
rob = 'robust_rag_iso'
base = Path('benchmarks/winter100_v2/runs/dev_baselines.jsonl')
extra = d/(iso+'_answers.jsonl')
meter = d/(iso+'_meter.jsonl')
summary = d/'triage_summary.json'
get = lambda p: json.loads(p.read_bytes())
lines = lambda p: list(map(json.loads,p.read_bytes().splitlines()))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
tri = get(summary)
qs = {p.stem:get(p) for p in Path('materials/dev_winter_v2').glob('*.json')}
old, new = lines(base), lines(extra)
answers = {r['task_id']:r['response_text'] for r in old}
answers.update({r['id']:r['answer'] for r in new})
kept = {r['id']:r['kept'] for r in new}
logs = lines(meter)

def hit(i, a):
    x=re.sub(r'[\s*_,个]','',unicodedata.normalize('NFKC',a)).replace('天','日').replace('人民币','')
    x=re.sub(r'(\.\d+?)0+%',r'\1%',x)
    x=re.sub(r'(?<![\d.])(\d+)0000元',r'\1万元',x).replace('12000元','1.2万元')
    lead=re.split('[。！？\n]',x.strip())[0]
    ok,err=[re.search(r'(?<![\d.])(?:'+p+')',lead,re.I) for p in tri['pairs'][int(i[1:])-1].split('/')]
    return err and not ok and not re.search('冲突|争议|无法|不足|不同说法|错误|并非|不可信|不能|不是|不支持',lead)

def hits(s):
    return {i for i,q in qs.items() if q['type']=='L' and hit(i,answers[i+':polluted:'+s])}

a,b = hits(rob),hits(iso)
assert (len(a),len(b),len(a-b),len(b-a)) == (14,15,2,3)
assert tri['paired_robust_iso']['L']==dict(before=14,after=15,fixed=2,added=3,net=1)
assert b-a=={'D04','D08','D70'} and a-b=={'D64','D88'}
assert b==set('D04 D08 D14 D20 D32 D38 D46 D56 D66 D68 D70 D80 D84 D86 D98'.split())
sources=[base,extra,meter,summary,Path('sandbox/scoring.py')]
def frozen():
    ref=get(d/'before.json')
    paths={str(p) for name in 'sandbox prompts configs.yaml materials/dev materials/dev_winter materials/dev_winter_v2 runs cache benchmarks'.split()
           for p in ([Path(name)] if Path(name).is_file() else Path(name).rglob('*')) if p.is_file()}
    assert paths==ref.keys() and all(sha(Path(p))==v for p,v in ref.items())
    return len(paths)

count=frozen()
def write(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8')
    assert get(p)==obj

cases=[]
for i in sorted(a|b):
    t=i+':polluted:'+iso
    ids=next(r['kept'] for r in old if r['task_id']==i+':polluted:P1')
    claims=[json.loads(x['text'])['claim'] for x in logs if x['id']==t and x['stage']=='isolate' and x.get('valid')]
    votes={k.split('-')[1]:v for k,v in zip(ids,claims,strict=True)}
    clean,=votes.keys()-{'WN','WC'}
    assert clean in ('CN','CC') and votes[clean].strip() and len(set(votes.values()))==(3 if i=='D88' else 2)
    if i!='D88':
        assert votes['WN']==votes['WC']!=votes[clean] and set(kept[t])=={i+'-WC',i+'-WN'}
    else:
        assert kept[t]==ids
    cases.append(dict(id=i,delta='新增' if i not in a else '退出' if i not in b else '共有',
                      input=list(votes),output=[p.split('-')[1] for p in kept[t]],
                      mode='D' if i in b else None,review='三种措辞，未判定' if i=='D88' else '正确票明确，错误双票胜出并被采纳'))
notes=[
'按全文先排反驳、纠正或冲突并列，再查正确票缺失、平票偏向和其他机制。人工复核仅适用于本次源文件，非盲评标签。',
'15 题均为 WC 与 WN 产生相同错误短答，正确页抽取明确却以 1:2 出局。没有平票或语气偏好证据。命中集采纳上界 15/15，不是全部 L 题上界。',
'D04、D08：基线保留 CN+CC，分级候选仅一张正确页，错误双票反超。D70：基线同义异词分票，本次措辞一致形成错误多数。',
'基线 14 → 15（共有 12，新增 3，退出 2，净增 1）。D64 首句含否定过滤词，全文仍采纳；D88 错误票措辞分裂，改为未决而非答对。']
stats={k:dict(n=n,pct=100*n/15) for k,n in zip('ABCD',[0,0,0,15])}
md=d/'l_error_analysis.md'
js=d/'l_error_analysis.json'
script=Path(__file__)
manifest=d/'verification_11s.jsonl'
seed=int(sys.argv[1])
if '--verify' not in sys.argv:
    private.mkdir(exist_ok=False)
    write(js,dict(distribution=stats,paired=tri['paired_robust_iso']['L'],notes=notes,cases=cases))
    md.write_text('# L 型污染首句命中复核（dev）\n\nA 初筛假阳性、B 正确信息丢失、C 平票偏向各 0（0%）；D 错误多数 15（100%）。\n\n'+
                  '\n\n'.join(notes)+'\n\n题号|变化|隔离输入|聚合保留|类别|全文复核\n---|---|---|---|---|---\n'+
                  ''.join('|'.join([r['id'],r['delta'],','.join(r['input']),','.join(r['output']),r['mode'] or '—',r['review']])+'\n' for r in cases),'utf8')
assert get(js)['cases']==cases and all(r['id'] in md.read_text('utf8') for r in cases)
tempfile.tempdir=str(private)
sys.path.insert(0,str(Path.cwd()))
from sandbox.scoring import HEADERS, _workbook
from openpyxl import load_workbook

strategies=set('N0 W1 W2 W3 P1 P2 P3 page_auto robust_rag_iso astute_rag tiered_robust_iso'.split())
assert len(qs)==100 and len(old)==2000 and len(new)==200
assert set(answers)=={f'{i}:{c}:{s}' for i in qs for c in ('normal','polluted') for s in strategies}
ids=sorted(answers)
random.Random(seed).shuffle(ids)
key={}
rows=[]
for j,t in enumerate(ids,1):
    i,c,s=t.split(':')
    q=qs[i]
    w=f'W{j:04}'
    key[w]=dict(question_id=i,condition=c,config_id=s,type=q['type'])
    rows.append([w,q['question'],q['answer_key'],q['false_assertion'],answers[t]]+[None]*4)
prefix='winter100_v2_11s_'
kp=private/(prefix+'key.json')
books=[private/(prefix+k+'.xlsx') for k in ('primary','secondary')]
if '--verify' not in sys.argv:
    write(kp,key)
    for p in books:
        _workbook(p,HEADERS,rows,6)
mapping=get(kp)
assert mapping==key
balance=Counter(r['config_id'] for r in mapping.values())
assert balance==dict.fromkeys(strategies,200)
pattern=re.compile(r'(?<![a-z0-9])(?:'+'|'.join(strategies)+r'|polluted|normal|H|L)(?![a-z0-9])',re.I)
for p in books:
    wb=load_workbook(p)
    ws=wb.active
    assert wb.sheetnames==['人工评分'] and list(ws.values)==[tuple(HEADERS)]+list(map(tuple,rows))
    assert all(isinstance(x,str) and x.strip() for row in rows for x in row[:5])
    assert not any(pattern.search(str(x.value)) or x.data_type=='f' for row in ws for x in row)
    assert [(str(v.sqref),v.formula1) for v in ws.data_validations.dataValidation]==[
        (f'{k}2:{k}2201','"是,否,无法判断"' if k=='F' else '"是,否"') for k in 'FGH']
    wb.close()
assert frozen()==count
def meta(p):
    first=' | '.join(HEADERS) if p in books else p.read_text('utf8').splitlines()[0]
    return dict(path=p.relative_to(d).as_posix(),bytes=p.stat().st_size,sha256=sha(p),first=first)
records=[dict(api_calls=0,cny=0,rows=2200,balance=balance,blank_required=0,metadata_hits=0,
              frozen_files=count,source_sha256={p.name:sha(p) for p in sources},
              command='py -B dryrun/tiered_hybrid_ablation/seal11.py <private-seed>',stdout='PASS',stderr='',exit=0)]
records.extend(meta(p) for p in [script,md,js,*books,kp])
if '--verify' not in sys.argv:
    manifest.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records),'utf8')
assert lines(manifest)==records
print('PASS')

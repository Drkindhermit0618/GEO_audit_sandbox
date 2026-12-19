from check import *
import difflib
# Rebuild the unmodified triage source in memory by reversing the adapter diff.
original=P('dryrun/winter100_triage/triage.py')
def rollback():
 import re
 lines=read(out/'triage.diff').splitlines(True)[2:]
 raw=read(original).splitlines(True)
 pos=0
 restored=[]
 for line in lines:
  if line.startswith('@@'):
   n=int(re.search(r'-(\d+)',line)[1])-1
   restored.extend(raw[pos:n])
   pos=n
  elif line[0] in ' -':
   restored.append(line[1:])
   pos+=1
 restored.extend(raw[pos:])
 data=''.join(restored).encode()
 if b'\r\n' in original.read_bytes():data=data.replace(b'\n',b'\r\n')
 return data
restored=hashlib.sha256(rollback()).hexdigest()
assert restored==sha(original)
before=get(out/'before.json')
after=freeze()
assert before==after
assert get(out/'audit.json')['count']==600
sources=[original,fix/'merged.json',fix/'recovered.jsonl',fix/'run.py',P('materials/sites.csv'),P('dryrun/winter100_triage/triage_summary.json'),P('dryrun/winter100_v2_triage/triage_summary.json')]
sources += [P('configs.yaml'),P('prompts/classify.txt'),bench/'requests.jsonl',
            bench/'runs/dev_baselines.jsonl',bench/'report.json',
            P('benchmarks/winter100/report.json')]
sources += [P('sandbox')/(x+'.py') for x in
            ('dev_strategies','baseline_runner','baselines','common','llm','retrieval')]
record=out/'verification.jsonl'
public='check.py run.py iso.py report.py verify.py report.md triage_summary.json'.split()
assert get(out/'audit.json')['tiered_robust_iso']['count']==200
assert len(get(out/'triage_summary.json')['groups'])==14*9
entries=[dict(frozen=len(before),changes=0,rollback_sha=restored,source_sha=sha(original),
              equal=True,method='DeepSeek/deepseek-flash, four workers, py -B',
              parent_path=None,parent_sha=None,next_revision=None,candidate_path=None)]
def manifest(p):
 b=p.read_bytes()
 entry=dict(name=p.name,path=p.relative_to(P.cwd().resolve()).as_posix() if p.is_absolute() else p.as_posix(),
            bytes=len(b),sha256=sha(p))
 if p.parent==out and p.name in public:
  entry['first']=b.decode('utf8').splitlines()[0]
 return entry
for p in sources:entries.append(manifest(p))
for p in sorted(out.iterdir()):
 if p.is_file() and p!=record:entries.append(manifest(p))
for r in map(json.loads,read(out/'commands.jsonl').splitlines()):
 entries.append(dict(previous_command=r['command'],exit=r['exit']))
commands=out/'private_iso'/'commands.jsonl'
history=commands if commands.exists() else record
for r in map(json.loads,read(history).splitlines()):
 if 'command' not in r:continue
 entries.append(r)
import re
secret=re.compile(rb'(?i)sk-[a-z0-9_-]{16,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|bearer\s+[\w.-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY|(?:api_key|token|password)["\x27]?\s*[:=]\s*["\x27][^"\x27]{8,}')
data=''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in entries).encode()
for b in [data]+[(out/n).read_bytes() for n in public]:
 assert len(b)<=50000000 and not secret.search(b)
 assert not re.search(rb'(?i)[a-z]:[\\/]+users[\\/]|"(?:response_text|answer|usage)"\s*:',b)
if '--write' in sys.argv:
 tmp=record.with_suffix('.tmp')
 tmp.write_bytes(data)
 tmp.replace(record)
assert record.read_bytes()==data
print(read(record).splitlines()[0],record.stat().st_size,sha(record))
for p in public:print(manifest(out/p))
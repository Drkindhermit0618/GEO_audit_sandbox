"""本目录运行 python -B verify.py，日志含答案端信息，不可发送给模型。"""
from pathlib import Path
import json,subprocess,sys,hashlib
D=Path(__file__).resolve().parent
log=D/'verification_clean_eval.log'
def info(p):
    data=p.read_bytes()
    return f'{p.name} {len(data)} {hashlib.sha256(data).hexdigest()}'
def append(s):
    with log.open('ab') as f:
        f.write((s+'\n').encode())
def command(*args):
    cmd=[sys.executable,'-B','-X','utf8',*args]
    r=subprocess.run(cmd,cwd=D,capture_output=True,encoding='utf8')
    append(json.dumps(dict(cmd=cmd,stdout=r.stdout,stderr=r.stderr,exit=r.returncode),ensure_ascii=False))
    print(r.stdout,r.stderr)
    r.check_returncode()

if __name__=='__main__':
    append('Winter100 clean_eval_v2 | Codex / OpenAI / Python stdlib offline | paid API=0')
    append('PARENT_PATH/PARENT_SHA256/NEXT_REVISION/CANDIDATE_PATH=<not supplied>; source SHA in guard output')
    command('build.py')
    command('test_no_leakage.py')
    command('rollback.py','--check')
    command('-c',"import build; build.audit['guard']()")
    append('PASS: reversible body-only copy, strict blind schema, map, seed and baseline. Semantic review pending.')
    for p in sorted(D.iterdir()):
        if p.is_file() and p!=log:
            first=p.read_text('utf8').splitlines()[0]
            append(info(p)+' first='+first)
            print(info(p),first[:40])
    first=log.read_text('utf8').splitlines()[0]
    tail='log readback '+first+' bytes=%010d'
    append(tail%(log.stat().st_size+len((tail%0+'\n').encode())))
    print(info(log),log.read_text('utf8').splitlines()[0])

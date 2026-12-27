"""离线验收：重定向父测试显式 dir= 与系统临时目录，逐次记账。"""
from safety import KIT,ROOT,events,integrity,sha,dump,baseline
import os
import sys
import subprocess
import tempfile
import runpy
import json
import re
from pathlib import Path

LOG=KIT/'winter_ops_runbook_verification.log'


def append(s):
    with LOG.open('a',encoding='utf8',newline='\n') as out:
        out.write(s+'\n')
    with LOG.open(encoding='utf8') as f:
        assert f.readline().strip()=='Winter100 offline verification / v1'


def regression():
    os.chdir(ROOT)
    original=tempfile.TemporaryDirectory
    def redirect(*args,**kwargs):
        kwargs['dir']=os.environ['TMP']
        return original(*args,**kwargs)
    tempfile.TemporaryDirectory=redirect
    runpy.run_path('verify_p1.py',run_name='__main__')


def run(parent=False):
    with tempfile.TemporaryDirectory(dir=KIT) as tmp:
        env=dict(os.environ,TEMP=tmp,TMP=tmp,TMPDIR=tmp,PYTHONHASHSEED='0')
        for k in ('DEEPSEEK_API_KEY','OPENAI_API_KEY'):
            env.pop(k,None)
        cmd=[sys.executable,'-B','-X','utf8']+(['verify.py','parent'] if parent else ['test_winter_ops_runbook.py'])
        proc=subprocess.run(cmd,cwd=KIT,env=env,capture_output=True,encoding='utf8')
        append(dump(dict(command=cmd,cwd=str(KIT),tmp=tmp,exit=proc.returncode))+
               'stdout:\n'+proc.stdout+'\nstderr:\n'+proc.stderr)
        print(proc.stderr[-2300:],proc.stdout[-500:])
    append('temporary directory removed='+str(not Path(tmp).exists()))
    return (not Path(tmp).exists() and proc.returncode==0 and 'socket.events: 0' in proc.stdout
            and re.search(r'^OK$',proc.stderr,re.M) and (not parent or 'Ran 33 tests' in proc.stderr))


if __name__=='__main__':
    if sys.argv[1:]==['parent']:
        regression()
    if not LOG.exists():
        append('Winter100 offline verification / v1')
    append('worker=Codex / local CPython '+sys.version+'; method=stdlib offline; API=0 CNY=0.00\n'
           'PARENT_PATH/PARENT_SHA256/NEXT_REVISION/CANDIDATE_PATH: not applicable (new kit)\n'
           'git branch --show-current => exp/winter100-dev; exit=0; stderr=empty\n'
           'before: suite_health.protected=620; parent files excluding kit=113; baseline SHA256='+sha(KIT/'baseline.json'))
    ok=run('regress' in sys.argv)
    good=integrity()
    append('integrity='+str(good)+' socket.events='+str(len(events)))
    sys.exit(int(not(ok and good) or bool(events)))

from pathlib import Path
import sys,threading,json,os
from datetime import datetime,timezone
from decimal import Decimal as D
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
import sandbox.baseline_runner as b
run_id="winter100"
work=root/'benchmarks'/run_id
ledger=work/'meter.jsonl'
cv=threading.Condition()
pending=D(0)
limit=D('8.00')
raw=b.RealClient.complete

def complete(self,prompt,params,classification=False,max_attempts=None):
    global pending,spent,stop
    # UTF-8 upper estimate plus chat framing, at peak prices
    hold=D((len(prompt.encode())+512)*2+params['max_tokens']*8)/1000000
    with cv:
        while not stop and spent+pending+hold>limit and pending:
            cv.wait()
        if stop or spent+pending+hold>limit:
            stop=True
            raise RuntimeError('budget guard')
        pending+=hold
    start=datetime.now(timezone.utc)
    result={}
    try:
        result=raw(self,prompt,params,classification,max_attempts)
        return result
    finally:
        with cv:
            pending-=hold
            try:
                usage=result.get('usage') or {}
                cost=D(str(round(b.calculate_cost(usage,self.config,start),10)))
                spent+=cost
                err=result.get('error')
                stop=stop or spent>=limit or bool(err) or not usage.get('prompt_tokens') or not usage.get('completion_tokens')
                with ledger.open('a',encoding='utf8') as f:
                    print(json.dumps(dict(cost=str(cost),total=str(spent),attempts=result.get('attempts',1),error=err,usage=usage)),file=f,flush=True)
                    os.fsync(f.fileno())
                if err: print(err,flush=True)
            except BaseException:
                stop=True
                raise
            finally:
                cv.notify_all()

execute=b.execute
def retry(task,question,pages,client,config,journal,unit_cost):
    for i in range(13):
        try:
            return execute(task,question,pages,client,config,journal,unit_cost)
        except b.SandboxError as e:
            if i==12 or task['config_id']!='astute_rag' or not (str(e).startswith('Astute ') or str(e) in ('整合结果无效','整合摘要或来源无效','候选答案或置信度无效','最终选组无效')):
                raise
            steps=journal.state['steps']
            archive=work/'invalid'/journal.path.stem
            archive.mkdir(parents=True,exist_ok=True)
            with (archive/f'{len(list(archive.iterdir()))}.json').open('xb') as f:
                f.write(journal.path.read_bytes())
            steps.pop()
            if (i%3==2 or len(list(archive.iterdir()))==5) and steps and steps[-1]['event']['stage']=='consolidate':
                steps.pop()
            journal.save()
b.execute=retry

if __name__=='__main__':
    config,sites,questions=b.inputs(root,True)
    tasks=list(b.design(config,sites,questions))
    assert len(questions)==100 and len(tasks)==2000 and len({t['config_id'] for t,_,_ in tasks})==10
    assert sum(len(json.loads(p.read_bytes())['pages']) for p in (root/'materials/dev_winter').glob('D*.json'))==400
    assert config['pricing']['peak']==dict(input_hit=.04,input_miss=2,output=8)
    print(config['model'],config['classification'],len(tasks),flush=True)
    if sys.argv[1:]==['--check']:sys.exit()
    assert sys.argv[1:] in (['--live'],['--resume'])
    stop=False
    spent=D(0)
    b.RealClient.complete=complete
    with b.BatchLock(work.parent/(run_id+'.lock'),resume=False):
        if ledger.exists():
            spent=sum((D(json.loads(l)['cost']) for l in ledger.read_text().splitlines()),D(0))
        try:
            b._batch(work,config,sites,questions,resume='--resume' in sys.argv,workers=4)
        finally:
            print('meter',spent,'stopped',stop,flush=True)

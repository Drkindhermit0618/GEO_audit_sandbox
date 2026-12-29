"""从逐页差异还原到本目录新副本，绝不覆盖现有文件。"""
import build as b
import tempfile,sys
from pathlib import Path

def restore(path):
    rows=b.read(b.FULL)
    changes={x['page_id']:x for x in b.read(b.PATCH)}
    for r in rows:
        for p in r['candidate_pages']:
            x=changes.pop(p['page_id'],None)
            if x:
                b.check(x['after']==p['body'],p['page_id'])
                p['body']=x['before']
    b.check(not changes,'unused changes')
    with path.open('xb') as f:
        for r in rows:
            f.write((b.json.dumps(r,ensure_ascii=False)+'\n').encode())
    print(path,path.stat().st_size,'restored',b.sha(path),'source',b.sha(b.SRC))
    b.check(b.sha(path)==b.sha(b.SRC)==b.audit['EXPECTED'],'rollback')
    print('byte-identical PASS')

if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        with tempfile.TemporaryDirectory(dir=b.HERE) as d:
            restore(Path(d)/'restored.jsonl')
    else:
        restore(b.HERE/'restored.jsonl')

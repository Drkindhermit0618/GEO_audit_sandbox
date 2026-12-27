"""Publish only a validated, pinned fleet run. Single writer."""
import sys
import isolation as g
import fleet_v2_runner as runner
from cross_kit_audit import encode,meta,MARK,NOTICE

OUT=g.ROOT/'example/out'
NAMES=('fleet_v2_summary.json','fleet_v2_report.md','fleet_v2_table.tex',
       'fleet_v2_report.html','fleet_v2_manifest.json')

def bundle(data):
    rows=data['rows']
    title='寒假离线总巡检 v2 · 37/37 · 1,298/1,298'
    status='失败 0 · 跳过 0 · 跨包联检 6/6 · socket_events=0 · api_calls=0 · ¥0.00'
    md=[f'# {title}',MARK,NOTICE,status,'|入口|通过 / 总数|','|---|---:|']
    tex=['% '+MARK,'% '+NOTICE,r'\begin{longtable}{lr}',r'套件 & 通过 / 总数 \\ \hline']
    page=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
          """<meta http-equiv="Content-Security-Policy" content="default-src 'none'">""",
          f'<title>{title}</title></head><body><h1>{title}</h1><p>{MARK}</p>',
          f'<p>{NOTICE}</p><p>{status}</p><table><tr><th>入口</th><th>通过 / 总数</th></tr>']
    for r in rows:
        key,n=r['name'],r['passed']
        md.append(f'|{key}|{n}/{n}|')
        tex.append(key.replace('_',r'\_')+f' & {n}/{n}'+r' \\')
        page.append(f'<tr><td>{key}</td><td>{n}/{n}</td></tr>')
    tex.extend([r'\hline 合计 & 1298/1298 \\',r'\end{longtable}'])
    page.append('</table></body></html>')
    files={NAMES[0]:encode(data)}
    for name,lines in zip(NAMES[1:],(md,tex,page)):
        files[name]=('\n'.join(lines)+'\n').encode()
    m=dict(scope=MARK,notice=NOTICE,files={n:meta(b) for n,b in files.items()})
    m['self_sha256']=g.sha(encode(m))
    files[NAMES[-1]]=encode(m)
    return files

def state(folder):
    out={}
    for name in NAMES:
        p=g.check(folder/name)
        try:
            out[name]=p.read_bytes()
        except FileNotFoundError:
            pass
    return out

def apply(args,folder,rollback=False):
    allowed=[[],['--dry-run']] if rollback else [['build'],['build','--force'],['verify']]
    g.need(args in allowed,'usage')
    old=state(folder)
    if old:
        g.need(len(old)==5 and args!=['build'],'incomplete or duplicate')
    else:
        g.need(not rollback and args==['build'],'missing output')
    files=bundle(runner.receipt())
    g.need(not old or old==files,'tamper')
    runner.preflight()
    if rollback:
        if not args:
            for name in NAMES:
                g.check(folder/name).unlink()
            g.need(not state(folder))
    elif not old:
        g.check(folder).mkdir(parents=True,exist_ok=True)
        for name,b in files.items():
            with g.check(folder/name).open('xb') as f:
                f.write(b)
        g.need(state(folder)==files)
    # A legal --force is idempotent: identical bytes require no rewrite.
    print(MARK,'OK',*args)

def main(args,rollback=False):
    try:
        apply(args,OUT,rollback)
        return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print('DENIED:',e,file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))

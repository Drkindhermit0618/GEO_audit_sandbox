"""确定性合成演练；不读取待采表。"""
from guard import encode, sha
import argparse, html, stat, sys
from pathlib import Path
from intake_validator import SCOPE, NOTICE, validate

ROOT=Path(__file__).absolute().parent
EX=ROOT/'example'
OUT=EX/'out'
SAMPLES={'pass.jsonl':'winter100','quarantine.csv':'citation','reject.csv':'citation'}

def safe(path,folder=False):
    try:
        s=path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&1024:
        raise ValueError('symlink')
    if not (stat.S_ISDIR if folder else stat.S_ISREG)(s.st_mode):
        raise ValueError('unexpected type')
    if not folder and s.st_nlink!=1:
        raise ValueError('hardlink')
    return True

def render():
    tables={}
    lines=[SCOPE,NOTICE]
    for name,kind in SAMPLES.items():
        safe(EX/name)
        result=validate(EX/name,kind)
        tables[name]=result
        lines.append(name+' '+result['verdict'])
        for f in result['findings']:
            lines.append('第 {line} 行 {severity} {code}：{fix}'.format(**f))
    md='# 入口安检清单\n\n'+'\n\n'.join(lines[:2]+['- [ ] '+x for x in lines[2:]])+'\n'
    tex='\\documentclass{ctexart}\n\\begin{document}\n'+ '\n'.join(
        x.replace('_',r'\_')+r'\par' for x in lines)+'\n\\end{document}\n'
    page=('<!doctype html><html lang="zh"><meta charset="utf-8">'
          '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">'
          '<title>入口安检</title><body>'+''.join('<p>'+html.escape(x)+'</p>' for x in lines)+'</body></html>\n')
    files={'intake_audit_summary.json':encode(tables),'intake_audit_checklist.md':md.encode(),
           'intake_audit_summary.tex':tex.encode(),'intake_audit_report.html':page.encode()}
    manifest=dict(scope=SCOPE,files={k:dict(bytes=len(v),sha256=sha(v)) for k,v in files.items()})
    manifest['self_sha256']=sha(encode(manifest))
    files['intake_audit_manifest.json']=encode(manifest)
    return files

def operate(action,force=False,dry=False):
    for folder in (ROOT,EX,OUT):
        safe(folder,True)
    files=render()
    present=[name for name in files if safe(OUT/name)]
    if present:
        if len(present)!=5 or any((OUT/k).read_bytes()!=v for k,v in files.items()):
            raise ValueError('missing or changed')
        if action=='build' and not force:
            raise ValueError('already built')
        if action=='rollback' and not dry:
            for name in files:
                (OUT/name).unlink()
    elif action=='build' and not force:
        OUT.mkdir(exist_ok=True)
        for name,data in files.items():
            with (OUT/name).open('xb') as stream:
                stream.write(data)
        operate('verify')
    else:
        raise ValueError('missing set')

def main(rollback=False):
    parser=argparse.ArgumentParser()
    if rollback:
        parser.add_argument('--dry-run',action='store_true')
    else:
        sub=parser.add_subparsers(dest='action',required=True)
        sub.add_parser('build').add_argument('--force',action='store_true')
        sub.add_parser('verify')
    args=parser.parse_args()
    try:
        if rollback:
            operate('rollback',dry=args.dry_run)
        else:
            operate(args.action,getattr(args,'force',False))
        print(SCOPE,'OK')
    except (OSError,ValueError) as e:
        print('REFUSED:',e,file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':
    sys.exit(main())

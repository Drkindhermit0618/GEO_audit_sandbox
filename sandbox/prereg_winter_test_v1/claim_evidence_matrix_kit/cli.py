"""Build and verify the fixed rehearsal bundle."""
import offline
import argparse
import hashlib
import html
import json
import os
import stat
import sys
from claim_auditor import BASE, LEDGER, NOTICE, SCOPE, STANDARD, audit

OUT = BASE/'example/out'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()

def tex(s):
    table = {x: '\\'+x for x in '#$%&_{}'}
    table.update({'\\':r'\textbackslash{}', '~':r'\textasciitilde{}','^':r'\textasciicircum{}'})
    return s.translate(str.maketrans(table))

def bundle():
    rows = audit(BASE/'example/sentences.md')
    info = [SCOPE, NOTICE, STANDARD] + [f'{k}: {v}' for k,v in LEDGER.items()]
    bad = sum(bool(r['errors']) for r in rows)
    info.append(f'共 {len(rows)} 句，标记 {bad} 句。')
    lines = [f"{i}. {r['sentence']} — {', '.join(r['errors']) or '未命中'} " +
             ''.join(r['suggestions']) for i,r in enumerate(rows,1)]
    md = '# 逐句核对\n\n' + '\n\n'.join(info+lines) + '\n'
    web = ("<!doctype html><html lang=zh><meta charset=utf-8>"
           "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'\">"
           "<title>逐句核对</title><body>" +
           ''.join('<p>'+html.escape(x)+'</p>' for x in info+lines) + '</body></html>\n')
    table = '\n'.join(tex(x)+r'\par' for x in info) + '\n' + r'\begin{tabular}{p{0.90\linewidth}}' + '\n'
    table += ''.join(tex(x)+r'\\'+'\n' for x in lines)+r'\end{tabular}'+'\n'
    data = {'claim_matrix_summary.json':encode(dict(scope=SCOPE,notice=NOTICE,standard=STANDARD,
            evidence=LEDGER,rows=rows,flagged=bad,total=len(rows)))+b'\n',
            'claim_matrix_report.md':md.encode(), 'claim_matrix_table.tex':table.encode(),
            'claim_matrix_report.html':web.encode()}
    manifest = dict(scope=SCOPE,files={k:dict(bytes=len(v),sha256=digest(v)) for k,v in data.items()})
    manifest['self_sha256'] = digest(encode(manifest))
    data['claim_matrix_manifest.json'] = encode(manifest)+b'\n'
    return data

def inspect(path, folder=False):
    try:
        st = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(st.st_mode) or getattr(st,'st_file_attributes',0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('symlink '+path.name)
    if not (stat.S_ISDIR if folder else stat.S_ISREG)(st.st_mode):
        raise ValueError('type '+path.name)
    if not folder and st.st_nlink != 1:
        raise ValueError('hardlink '+path.name)
    return True

def run(mode, force=False, dry=False):
    for p in (BASE, OUT.parent, OUT):
        inspect(p, True)
    data = bundle()
    present = [k for k in data if inspect(OUT/k)]
    if not present and mode == 'build' and not force:
        OUT.mkdir(exist_ok=True)
        for name, blob in data.items():
            with (OUT/name).open('xb') as stream:
                stream.write(blob)
    elif len(present) != len(data):
        raise ValueError('missing bundle member')
    elif mode == 'build' and not force:
        raise ValueError('already built')
    for name, blob in data.items():
        if not inspect(OUT/name) or (OUT/name).read_bytes() != blob:
            raise ValueError('mismatch '+name)
    if mode == 'rollback' and not dry:
        for name in data:
            (OUT/name).unlink()
    print(SCOPE,mode,'dry-run' if dry else 'OK',len(data))
    return 0

def main(rollback=False):
    parser = argparse.ArgumentParser()
    if rollback:
        parser.add_argument('--dry-run',action='store_true')
        args = parser.parse_args()
        params = ('rollback',False,args.dry_run)
    else:
        subs = parser.add_subparsers(dest='mode',required=True)
        subs.add_parser('build').add_argument('--force',action='store_true')
        subs.add_parser('verify')
        args = parser.parse_args()
        params = (args.mode,getattr(args,'force',False))
    try:
        return run(*params)
    except (ValueError,OSError) as exc:
        print('REFUSED:',exc,file=sys.stderr)
        return 2

if __name__ == '__main__':
    sys.exit(main())

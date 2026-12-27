"""离线归档五件套：build [--force] / verify。"""
import archive_auditor as a
import hashlib
import html
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

ROOT = Path(__file__).absolute().parent
OUT = ROOT/'example'/'out'
MANIFEST = 'archive_audit_manifest.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+'\n').encode()


def render():
    s = a.audit_archive(a.examples())
    metrics = [('404 失效率','link_rot_rate'), ('不可读 U 占比','unreadable_u_rate'),
               ('高漂移占比','high_drift_rate'), ('U 敏感性区间宽度','sensitivity_width')]
    values = [(name,format(s[key],'.2%')) for name,key in metrics]
    notes = [a.NOTICE, f"合成引用 N={s['citations']}，规范 URL {s['unique_urls']} 个，U={s['u_count']}。"
             '按引用计数，去重仅用于归档索引。',
             '失效仅计 404；不可读含 403、404、付费墙和 JS 空页。延迟 >24h 预警，>168h 高风险；不证明正文已变化。',
             '若可判定引用中有 m 条错配，最优/最差界为 m/N 与 (m+U)/N，宽度 U/N。未实测 m。',
             f"跨域重定向 {sum(r['cross_domain_redirect'] for r in s['rows'])} 条：人工核查网站代理等级是否偏移。"]
    md = '# '+a.SCOPE+'\n\n'+'\n\n'.join(notes)+'\n\n|指标|合成值|\n|---|---:|\n'
    md += ''.join(f'|{k}|{v}|\n' for k,v in values)
    page = ('<!doctype html>\n<html lang="zh"><meta charset="utf-8">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">'
            '<title>合成归档审计</title><h1>'+a.SCOPE+'</h1>')
    page += ''.join('<p>'+html.escape(t)+'</p>' for t in notes)
    page += '<table>'+''.join(f'<tr><th>{k}</th><td>{v}</td></tr>' for k,v in values)+'</table></html>\n'
    tex = '% '+a.SCOPE+'\n'+''.join('% '+t+'\n' for t in notes)+'\\begin{tabular}{lr}\n'
    tex += ''.join(k+' & '+v.replace('%',r'\%')+r' \\'+'\n' for k,v in values)+'\\end{tabular}\n'
    files = {'archive_audit_summary.json':encode(s),'archive_audit_report.md':md.encode(),
             'archive_audit_table.tex':tex.encode(),'archive_audit_report.html':page.encode()}
    manifest = dict(scope=a.SCOPE,notice=a.NOTICE,
                    files={k:dict(bytes=len(v),sha256=sha(v)) for k,v in files.items()})
    manifest['self_sha256'] = sha(encode(manifest))
    files[MANIFEST] = encode(manifest)
    return files


def check(path, directory=False):
    try:
        st = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(st.st_mode) or getattr(st,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('symlink '+str(path))
    if directory:
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError('directory')
    elif not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise ValueError('hardlink '+str(path))
    return True


def operate(action, out=OUT):
    a.runtime()
    files = render()
    for p in (out.parent.parent,out.parent,out):
        check(p,True)
    found = [name for name in files if check(out/name)]
    if found or action != 'build':
        if len(found)!=5:
            raise ValueError('incomplete')
        for name,data in files.items():
            if (out/name).read_bytes()!=data:
                raise ValueError('tampered '+name)
        if action=='build':
            raise ValueError('exists')
    if action=='rollback':
        for name in files:
            (out/name).unlink()
    elif action in ('build','force'):
        out.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            for name,data in files.items():
                (Path(tmp)/name).write_bytes(data)
            for name in files:
                os.replace(Path(tmp)/name,out/name)
    elif action not in ('verify','dry-run'):
        raise ValueError('action')
    if a.events:
        raise ValueError('network')
    print(a.SCOPE,action,'5 socket_events=0 api_calls=0 ¥0.00')


def main(rollback=False):
    choices = {():'rollback',('--dry-run',):'dry-run'} if rollback else {
        ('build',):'build',('build','--force'):'force',('verify',):'verify'}
    try:
        operate(choices[tuple(sys.argv[1:])])
    except (KeyError,ValueError,OSError) as exc:
        print(a.SCOPE,repr(exc),file=sys.stderr)
        return 2
    return 0


if __name__=='__main__':
    sys.exit(main())

"""固定路径构建；按当前引擎重算全部字节，不信任磁盘清单。"""
from downgrade_engine import ROOT, SCOPE, NOTICE, scenarios
import argparse
import hashlib
import html
import json
import stat

OUT = ROOT/'example'/'out'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def encode(x):
    return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()

def products():
    rows = scenarios()
    md = ['# 寒假结果分叉｜合成演练', SCOPE, NOTICE,
          '三柱依次为引用错配、防御优势、自动判分失真。以下仅列假设成立时的写作边界。']
    page = ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
            """<meta http-equiv="Content-Security-Policy" content="default-src 'none'">""",
            '<title>寒假结果分叉</title></head><body><h1>寒假结果分叉｜合成演练</h1>',
            f'<p>{SCOPE}</p><p>{NOTICE}</p>']
    tex = ['% '+SCOPE,'% '+NOTICE,r'\begin{tabular}{lllll}',
           r'情景 & 错配 & 防御 & 判分 & arXiv \\ \hline']
    for row in rows:
        title = ' · '.join(row[k] for k in ('id','title','arxiv'))
        states = [c['detail'] for c in row['claims']]
        tex.append(' & '.join([row['id'],*states,row['arxiv']]).replace('_',r'\_')+r' \\')
        md.append('## '+title)
        page.append('<h2>'+html.escape(title)+'</h2>')
        x = row['inputs']
        lines = [f"双盲 {x['n']} 条｜κ {x['kappa']}，α {x['alpha']}｜平台 {x['platforms']}｜"
                 f"U {x['u_share']:.0%}，界 [{x['worst']}, {x['best']}]，阈值 {x['threshold']}｜"
                 f"假设完成真实留出：{x['real_holdout']}",
                 *[c['claim']+'：'+c['detail'] for c in row['claims']],
                 '路线：'+ '；'.join(row['hold_reasons'] or row['routes'] or [row['mentor']]),
                 '允许：'+'；'.join(row['allowed']), '禁止：'+'；'.join(row['forbidden']),row['mentor']]
        for line in lines:
            md.append(line)
            page.append('<p>'+html.escape(line)+'</p>')
    page.append('</body></html>')
    tex.append(r'\end{tabular}')
    files = {'downgrade_scenarios_summary.json':encode(rows),
             'downgrade_playbook.md':('\n\n'.join(md)+'\n').encode(),
             'downgrade_matrix.tex':('\n'.join(tex)+'\n').encode(),
             'downgrade_report.html':('\n'.join(page)+'\n').encode()}
    manifest = dict(scope=SCOPE,notice=NOTICE,files={
        n:dict(bytes=len(b),sha256=sha(b)) for n,b in files.items()})
    manifest['self_sha256'] = sha(encode(manifest))
    files['downgrade_manifest.json'] = encode(manifest)
    return files

def inspect(path, directory=False):
    try:
        s = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&1024:
        raise ValueError('symlink/reparse '+path.name)
    if not (stat.S_ISDIR if directory else stat.S_ISREG)(s.st_mode):
        raise ValueError('类型不符 '+path.name)
    if not directory and s.st_nlink != 1:
        raise ValueError('hardlink '+path.name)
    return True

def act(mode):
    files = products()
    for folder in (ROOT,OUT.parent,OUT):
        inspect(folder,True)
    for name,data in files.items():
        path = OUT/name
        present = inspect(path)
        if mode=='build':
            if present:
                raise ValueError('已存在 '+name)
        elif not present or path.read_bytes()!=data:
            raise ValueError('缺件或篡改 '+name)
    if mode=='build':
        OUT.mkdir(parents=True,exist_ok=True)
        for name,data in files.items():
            with (OUT/name).open('xb') as f:
                f.write(data)
    elif mode=='rollback':
        for name in files:
            (OUT/name).unlink()
    # force 对完整的确定性构建幂等，无须重新写入。
    print(mode,'OK',len(files))

def main(rollback=False):
    p = argparse.ArgumentParser()
    if rollback:
        p.add_argument('--dry-run',action='store_true')
        mode = 'dry-run' if p.parse_args().dry_run else 'rollback'
    else:
        p.add_argument('action',choices=['build','verify'])
        p.add_argument('--force',action='store_true')
        a = p.parse_args()
        if a.force and a.action!='build':
            p.error('force 仅用于 build')
        mode = 'force' if a.force else a.action
    try:
        act(mode)
    except (ValueError,OSError) as e:
        p.error(str(e))

if __name__=='__main__':
    main()

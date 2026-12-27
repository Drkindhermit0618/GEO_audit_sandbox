"""Generate only fixed, synthetic desk outputs."""
import offline
import argparse
from pathlib import Path
import stat
import sys
from arbitration_desk import SCOPE, NOTICE, digest, encode, rehearsal, require, runtime

ROOT = Path(__file__).absolute().parent
OUT = ROOT / 'example' / 'out'


def render():
    data = rehearsal()
    packet = [f'# {SCOPE}', NOTICE, '', '|编号|候选等级（字典序）|', '|---|---|']
    for item in data['high']['packet']:
        packet.append('|{}|{}|'.format(item['id'], ' / '.join(item['candidates'])))
    table = ['% ' + SCOPE, '% ' + NOTICE, r'\begin{tabular}{lrrrr}',
             r'组别 & 样本 & 一致率 & $\kappa$ & $\alpha$ \\']
    html = ['<!doctype html><html lang="zh"><head><meta charset="utf-8">',
            """<meta http-equiv="Content-Security-Policy" content="default-src 'none'">""",
            '<title>一致性诊断</title></head><body>', f'<h1>{SCOPE}</h1><p>{NOTICE}</p>']
    for name in ('high', 'low'):
        result = data[name]
        html.append(f"<h2>{result['status']}</h2>")
        for g, m in dict(all=result['overall'], **result['groups']).items():
            values = [name+'-'+g, str(m['n'])] + [f'{m[k]:.5f}' for k in ('agreement','kappa','alpha')]
            table.append(' & '.join(values) + r' \\')
            html.append('<p>{}：n={}，一致率={}，κ={}，α={}</p>'.format(*values))
    high = data['high']
    html.append(f"<p>分歧 {len(high['packet'])}，新判 U {high['u_upgrades']}，"
                f"占分歧 {high['u_upgrade_share']:.2%}。</p></body></html>")
    table.append(r'\end{tabular}')
    files = {'arbitration_summary.json': encode(data)}
    for suffix, lines in [('packet.md',packet), ('table.tex',table), ('report.html',html)]:
        files['arbitration_'+suffix] = ('\n'.join(lines)+'\n').encode()
    manifest = dict(scope=SCOPE, files={n: dict(bytes=len(b), sha256=digest(b)) for n,b in files.items()})
    manifest['self_sha256'] = digest(encode(manifest))
    files['arbitration_manifest.json'] = encode(manifest)
    return files


def present(path, directory=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    require(not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and not stat.S_ISLNK(info.st_mode), 'symlink')
    if directory:
        require(stat.S_ISDIR(info.st_mode), 'directory')
    else:
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'hardlink or non-file')
    return True


def operate(action, force=False, dry=False):
    runtime()
    files = render()
    for folder in (ROOT, OUT.parent, OUT):
        present(folder, True)
    found = [n for n in files if present(OUT/n)]
    if action == 'build' and not force:
        require(not found, 'already built')
        OUT.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            with (OUT/name).open('xb') as fp:
                fp.write(content)
    else:
        require(len(found) == len(files), 'missing')
        for name, content in files.items():
            require((OUT/name).read_bytes() == content, 'tamper: '+name)
        if action == 'rollback' and not dry:
            for name in files:
                (OUT/name).unlink()
            return
        # A verified force rebuild is byte-identical: do not rewrite existing files.
    for name, content in files.items():
        require((OUT/name).read_bytes() == content, 'readback')
        print(name, len(content), digest(content))


def main(rollback=False):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    if rollback:
        parser.add_argument('--dry-run', action='store_true')
    else:
        sub = parser.add_subparsers(dest='action', required=True)
        sub.add_parser('build', allow_abbrev=False).add_argument('--force', action='store_true')
        sub.add_parser('verify')
    args = parser.parse_args()
    try:
        if rollback:
            operate('rollback', dry=args.dry_run)
        else:
            operate(args.action, getattr(args, 'force', False))
        print(SCOPE, 'socket_events=0 api_calls=0 ¥0.00')
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())

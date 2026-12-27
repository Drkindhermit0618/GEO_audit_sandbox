"""EMPTY_FIGURE_SPEC_ONLY / SYNTHETIC_REHEARSAL"""
import figure_spec_auditor as spec
import argparse
import hashlib
import html
import json
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).absolute().parent
OUT = ROOT / "example" / "out"
MANIFEST = "figure_spec_manifest.json"


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)+"\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def tex_escape(s):
    return "".join("\\"+c if c in "%_&#{}$" else c for c in s)


def render():
    spec.validate(spec.CARDS)
    intro = [spec.TAG, spec.STANDARD, spec.SCOPE]
    title = "先填图注，再选图｜论文空图设计卡"
    md = ["# "+title, *intro, "## 拦截规则", *("- "+r for r in spec.RULES)]
    tex = ["% "+s for s in intro] + [r"\section*{"+title+"}"]
    page = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
            """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'">""",
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{title}</title><main><h1>{title}</h1>",
            *(f"<p>{html.escape(s)}</p>" for s in intro), "<h2>拦截规则</h2><ul>",
            *(f"<li>{html.escape(r)}</li>" for r in spec.RULES), "</ul>"]
    for c in spec.CARDS:
        heading = c["figure_id"]+" · "+c["judgment_task"]
        md.append("## "+heading)
        tex.append(r"\subsection*{"+tex_escape(heading)+"}")
        page.append(f"<article><h2>{html.escape(heading)}</h2><dl>")
        for i in [7, 5, 6, 8, 9, 10, 11, 12, 2, 3, 4]:
            label, value = spec.LABELS[i], c[spec.FIELDS[i]]
            md.append(f"**{label}**：{value}")
            tex.append(r"\noindent\textbf{"+label+"}："+tex_escape(value)+r"\par")
            page.append(f"<dt><strong>{label}</strong></dt><dd>{html.escape(value)}</dd>")
        page.append("</dl></article><hr>")
    page.append("</main></html>")
    files = {
        "figure_spec_summary.json": encode(dict(boundary=spec.TAG, standard=spec.STANDARD,
            scope=spec.SCOPE, rules=spec.RULES, cards=spec.CARDS, count=len(spec.CARDS))),
        "figure_spec_cards.md": ("\n\n".join(md)+"\n").encode(),
        "figure_spec_cards.tex": ("\n".join(tex)+"\n").encode(),
        "figure_spec_report.html": ("\n".join(page)+"\n").encode(),
    }
    manifest = dict(boundary=spec.TAG, standard=spec.STANDARD,
                    files={k:dict(bytes=len(v), sha256=digest(v)) for k,v in files.items()},
                    self_hash_rule="SHA-256 of sorted UTF-8 JSON (indent=2, LF ending) without self_sha256")
    manifest["self_sha256"] = digest(encode(manifest))
    files[MANIFEST] = encode(manifest)
    return files


def check(path, directory=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or stat.S_ISLNK(info.st_mode)
            or not (stat.S_ISDIR(info.st_mode) if directory else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError(f"unsafe path: {path}")
    return True


def run(action, force=False, dry=False):
    files = render()
    for d in (ROOT, OUT.parent, OUT):
        check(d, True)
    found = [name for name in files if check(OUT/name)]
    if found:
        if len(found) != len(files) or any((OUT/k).read_bytes()!=v for k,v in files.items()):
            raise ValueError("incomplete or altered output")
        if action == "build" and not force:
            raise ValueError("already built")
    elif action != "build":
        raise ValueError("missing output")
    if action == "build":
        OUT.mkdir(parents=True, exist_ok=True)
        for k,v in files.items():
            path = OUT/k
            if found:
                path.unlink()
            with path.open("xb") as f:
                f.write(v)
        if any(not check(OUT/k) or (OUT/k).read_bytes()!=v for k,v in files.items()):
            raise ValueError("write-back failed")
    elif action == "rollback" and not dry:
        for k in files:
            (OUT/k).unlink()
    print(spec.TAG, action, "dry-run" if dry else "", *files)


def main(argv=None, rollback=False):
    parser = argparse.ArgumentParser()
    if rollback:
        parser.add_argument("--dry-run", action="store_true")
    else:
        sub = parser.add_subparsers(dest="action", required=True)
        sub.add_parser("build").add_argument("--force", action="store_true")
        sub.add_parser("verify")
    args = parser.parse_args(argv)
    try:
        if rollback:
            run("rollback", dry=args.dry_run)
        else:
            run(args.action, getattr(args, "force", False))
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    finally:
        print(f"socket_events={len(spec.EVENTS)} api_calls=0 ¥0.00")
    return 2 if spec.EVENTS else 0


if __name__ == "__main__":
    sys.exit(main())

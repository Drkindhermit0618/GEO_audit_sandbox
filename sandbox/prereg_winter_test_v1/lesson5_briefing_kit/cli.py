"""SYNTHETIC_REHEARSAL / BRIEFING_AUDIT"""
import sys
events = []
def guard(event,args):
    if event.startswith("socket."):
        events.append(event)
        raise PermissionError(event)
sys.addaudithook(guard)

import argparse, hashlib, html, json, stat
from pathlib import Path
from briefing_auditor import TAG, STANDARD, SECTIONS, COLUMNS, CARDS, audit

OUT = Path(__file__).absolute().parent/"example"/"out"
MANIFEST = "briefing_manifest.json"
CSP = ("default-src 'none'; base-uri 'none'; form-action 'none'; "
       "object-src 'none'; connect-src 'none'; frame-src 'none'")
def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()

def digest(data):
    return hashlib.sha256(data).hexdigest()

def tex(s):
    return "".join({"\\":r"\textbackslash{}", "^":r"\textasciicircum{}",
                    "~":r"\textasciitilde{}"}.get(c,"\\"+c if c in "#%&_{}$" else c) for c in s)

def render():
    md=["# 第五课 · A 路线", TAG, STANDARD]
    latex=["% "+TAG,"% "+STANDARD,r"\documentclass{ctexart}",r"\begin{document}",tex(TAG)+r"\par",STANDARD]
    page=['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
          f'<meta http-equiv="Content-Security-Policy" content="{CSP}">',
          '<title>第五课 · 借法与决策</title><main><h1>组会决策台</h1>',TAG,
          "<p>"+STANDARD+"</p><p>两张合成卡 · 六段与三栏规则通过 · 非实验结果</p>"]
    for title,card in zip(("张子卿老师｜开工前 3 分钟","RobustRAG｜借法而非复刻"),CARDS,strict=True):
        audit(card)
        md.append("## "+title)
        latex.append(r"\section*{"+tex(title)+"}")
        page.append("<article><h2>"+html.escape(title)+"</h2>")
        rows=[(labels[0],card[k]) for k,labels in SECTIONS.items()]
        rows.append(("证据边界",{name:card[k] for k,name in COLUMNS.items()}))
        for heading,row in rows:
            md.append("### "+heading)
            latex.append(r"\subsection*{"+heading+"}")
            page.append("<h3>"+heading+"</h3><dl>")
            for name,value in row.items():
                md.append(f"- **{name}**：{value}")
                latex.append(r"\noindent\textbf{"+name+"}："+tex(value)+r"\par")
                page.append("<dt>"+name+"</dt><dd>"+html.escape(value)+"</dd>")
            page.append("</dl>")
        page.append("</article>")
    latex.append(r"\end{document}")
    page.append("</main></html>")
    files={"briefing_summary.json":encoded(dict(scope=TAG,standard=STANDARD,cards=CARDS,passed=len(CARDS))),
           "briefing_cards.md":("\n\n".join(md)+"\n").encode(),
           "briefing_cards.tex":("\n".join(latex)+"\n").encode(),
           "briefing_report.html":("\n".join(page)+"\n").encode()}
    manifest=dict(scope=TAG,standard=STANDARD,
                  files={n:dict(bytes=len(v),sha256=digest(v)) for n,v in files.items()},
                  self_rule="SHA-256 of sorted indented UTF-8 JSON + LF without self_sha256; bytes includes self_sha256",
                  bytes=0)
    while True:
        manifest["self_sha256"]=digest(encoded(manifest))
        data=encoded(manifest)
        if len(data)==manifest["bytes"]:
            files[MANIFEST]=data
            return files
        del manifest["self_sha256"]
        manifest["bytes"]=len(data)

def check(path,directory=False):
    try:
        s=path.lstat()
    except FileNotFoundError:
        return False
    if (stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&1024 or
        not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink==1)):
        raise ValueError("链接或类型异常："+str(path))
    return True

def operate(action,force=False,dry=False,out=OUT):
    files=render()
    for p in [*reversed(out.parents),out]:
        check(p,True)
    present=[n for n in files if check(out/n)]
    if present:
        if len(present)!=len(files):
            raise ValueError("不完整产物")
        for n,data in files.items():
            if (out/n).read_bytes()!=data:
                raise ValueError("内容不符："+n)
        if action=="build" and not force:
            raise ValueError("已存在")
    elif action!="build" or force:
        raise ValueError("没有完整构建")
    if action=="rollback" and not dry:
        for n in files:
            (out/n).unlink()
    if action=="build":
        out.mkdir(parents=True,exist_ok=True)
        for n,data in files.items():
            with (out/n).open("wb" if force else "xb") as f:
                f.write(data)
        operate("verify",out=out)
    return list(files)

def main(argv=None,rollback=False,out=OUT):
    parser=argparse.ArgumentParser(allow_abbrev=False)
    if rollback:
        parser.add_argument("--dry-run",action="store_true")
        parser.set_defaults(action="rollback",force=False)
    else:
        parser.add_argument("action",choices=["build","verify"])
        parser.add_argument("--force",action="store_true")
        parser.set_defaults(dry_run=False)
    args=parser.parse_args(argv)
    try:
        if args.force and args.action!="build":
            raise ValueError("仅 build 可强制重建")
        print(TAG,args.action,"dry-run" if args.dry_run else "",operate(args.action,args.force,args.dry_run,out))
        return 0
    except (OSError,ValueError) as e:
        print("拒绝：",e,file=sys.stderr)
        return 2
    finally:
        print("socket_events=%d api_calls=0 ¥0.00"%len(events))

if __name__=="__main__":
    sys.exit(main())

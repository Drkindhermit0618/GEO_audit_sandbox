"""Offline submission inspection. Paths are confined to this kit."""
import sys
events = []
def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise RuntimeError(event)

sys.addaudithook(offline)
import hashlib
import html
import json
import os
import re
import stat
import tempfile
import unicodedata
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent
EXT = {".tex", ".bib", ".md", ".py", ".json", ".txt", ".csv"}
MAN = "blind_manifest.json"
REPORTS = {"blind_report.md", "blind_report.html"}
VERSION = "1.0"
LABEL = dict(PERSON_NAME="PERSON", AFFILIATION="AFFILIATION", REPO_HANDLE="REPO",
             LOCAL_PATH="PATH", CONTACT="CONTACT", GRANT_CONTEST="GRANT", LATEX_META="META")
DEFAULT = {
    "PERSON_NAME": r"阚槿旭|李晨瑞|王飞林|管心怡|李奕铭|张子卿",
    "AFFILIATION": r"中南财经政法大学|ZUEL|Zhongnan\s+University\s+of\s+Economics\s+and\s+Law|信息工程学院|School\s+of\s+Information\s+Engineering",
    "REPO_HANDLE": r"(?:https?://)?(?:www\.)?github\.com/[\w.-]+(?:/[\w.-]+)*|Drkindhermit0618|KindHermit|GEO_audit_sandbox",
    "LOCAL_PATH": r"""(?:(?<![A-Z])[A-Z]:[\\/]+|/(?:Users|home|root|var|tmp|opt|mnt|private|Volumes|usr|data)/|\\\\[\w.-]+\\)[^\s"'<>;,{}()\]]+""",
    "CONTACT": r"""[\w.+%-]+@[\w.-]+\.[a-z]{2,}|(?<![a-f0-9])(?:\+?86[ -]?)?1[3-9]\d[ -]?\d{4}[ -]?\d{4}(?![a-f0-9])|(?:sk-|gh[pousr]_|github_pat_)[\w.-]+|(?:api[_-]?key|token|secret)\s*[:=]\s*[\w.-]+|bearer\s+[\w.-]+""",
    "GRANT_CONTEST": r"博文杯|大创|明理杯|(?:项目资助编号|项目编号|资助编号|基金编号|\bgrant\b\s*(?:no\.?|number|#|id)?)\s*[:：#]?\s*[\w.-]*",
}
for family, a, b in [("kan","jin","xu"),("li","chen","rui"),("wang","fei","lin"),
                     ("guan","xin","yi"),("li","yi","ming"),("zhang","zi","qing")]:
    given = a + r"[\s._-]*" + b
    for pair in ((family,given),(given,family)):
        DEFAULT["PERSON_NAME"] += "|" + r"[\s,._-]*".join(pair)

def need(ok, msg="integrity check failed"):
    if not ok:
        raise ValueError(msg)

def safe(path):
    p = Path(path)
    need(".." not in p.parts, "parent traversal")
    p = p.absolute()
    need(p.is_relative_to(ROOT), "outside kit")
    cur = ROOT
    for part in ("", *p.relative_to(ROOT).parts):
        need(not part or (part.casefold() not in {"test","held_out"} and
             ":" not in part and not part.endswith((" ", ".")) and not Path(part).is_reserved()),
             "unsafe component")
        cur /= part
        need(not cur.is_symlink(), "symlink")
        try:
            st = cur.lstat()
        except FileNotFoundError:
            continue
        need(not getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
             "reparse point")
        need(stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink == 1),
             "special file or hard link")
    need(p.resolve() == p, "alias")
    return p

def tree(root, strict=False):
    need(safe(root).is_dir(), "missing directory")
    result = {}
    def visit(d):
        for f in sorted(d.iterdir()):
            safe(f)
            if f.is_dir():
                visit(f)
            elif strict or f.suffix.lower() in EXT:
                result[f.relative_to(root).as_posix()] = f
    visit(root)
    return result

def sha(data):
    return hashlib.sha256(data).hexdigest()

def encode(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2)+"\n").encode()

def norm(s):
    return unicodedata.normalize("NFKC", s)

def rules(path=None):
    extra = json.loads(safe(path).read_bytes()) if path else {}
    need(isinstance(extra, dict))
    patterns = dict(DEFAULT)
    for cat, words in extra.items():
        need(cat in LABEL and isinstance(words,list), "unknown category or invalid list")
        for w in words:
            need(isinstance(w,str) and w.strip(), "invalid literal")
            patterns[cat] = patterns.get(cat, "(?!)") + "|" + re.escape(norm(w))
    return {k:re.compile(v,re.I) for k,v in patterns.items()}

def balanced(s, start):
    depth = 1
    for m in re.finditer(r"\\.|[{}]",s[start:]):
        if m[0] in ("{","}"):
            depth += 1 if m[0]=="{" else -1
            if not depth:
                return start+m.end()
    return len(s)

def metadata(s, patterns):
    for m in re.finditer(r"\\(author|affiliation|thanks|institute)\s*(?:\[[^\]]*\]\s*)?\{|\b(pdfauthor|pdftitle)\s*=\s*\{?",s,re.I):
        key = (m[1] or m[2]).lower()
        braces = m[0].endswith("{")
        end = balanced(s,m.end()) if braces else m.end()+re.match(r"[^,}\r\n]*",s[m.end()]).end()
        value = s[m.end():end-int(braces)].strip()
        if key=="pdftitle" and not any(p.search(value) for p in patterns.values()) and not re.search(r"\b(?:by|author|university)\b|作者|大学",value,re.I):
            continue
        replacement = (r"\author{Anonymous Author(s)}" if key=="author" else
                       key+"={Anonymous}" if m[2] else "")
        if s[m.start():end] != replacement:
            yield m.start(),end,"LATEX_META",replacement
    for m in re.finditer(r"\\(?:begin\s*\{acknowledg(?:e)?ments?\}|acknowledg(?:e)?ments?\b|section\*?\s*\{acknowledg(?:e)?ments?\})",s,re.I):
        rest = s[m.end():]
        stop = re.search(r"\\end\s*\{acknowledg(?:e)?ments?\}|\\(?:section|bibliography|end\s*\{document\}|appendix)",rest,re.I)
        end = len(s) if not stop else m.end()+(stop.end() if "acknowledg" in stop[0].lower() else stop.start())
        arg = re.match(r"\s*\{",rest)
        if arg and not m[0].lower().startswith("\\begin"):
            end = balanced(s,m.end()+arg.end())
        yield m.start(),end,"LATEX_META","% Anonymous acknowledgments removed\n"

def transform(raw, name, patterns):
    # Offset map preserves original non-sensitive typography.
    chunks = [norm(c) for c in raw]
    s = "".join(chunks)
    pos = [i for i,c in enumerate(chunks) for _ in c]+[len(raw)]
    spans = list(metadata(s,patterns))
    for m in re.finditer(r"""["']?(?:api[_-]?key|token|secret)["']?\s*[:=]\s*(["'])([^"'\n]+)\1""",s,re.I):
        if not re.fullmatch(r"\[ANONYMIZED_[A-Z]+\]",m[2]):
            spans.append((*m.span(2),"CONTACT","[ANONYMIZED_CONTACT]"))
    for cat,p in patterns.items():
        for m in p.finditer(s):
            spans.append((m.start(),m.end(),cat,"[ANONYMIZED_"+LABEL[cat]+"]"))
    hits, out, cursor = [], [], 0
    for a,b,cat,repl in sorted(set(spans),key=lambda t:(t[0],t[2]!="LATEX_META",-t[1])):
        start,end = pos[a],pos[b-1]+1
        hits.append(dict(file=name,line=raw.count("\n",0,start)+1,category=cat,
                         severity="WARN" if cat=="GRANT_CONTEST" else "ERROR",
                         context="…[ANONYMIZED_"+LABEL[cat]+"]…"))
        if start>=cursor:
            out.extend((raw[cursor:start],repl))
        cursor=max(end,cursor)
    clean = "".join(out)+raw[cursor:]
    # Show a local masked window only where line offsets remain aligned.
    if raw.count("\n")==clean.count("\n"):
        lines=clean.split("\n")
        for h in hits:
            line=lines[h["line"]-1]
            token="[ANONYMIZED_"+LABEL[h["category"]]+"]"
            i=line.find(token)
            if i>=0:
                h["context"]=line[max(0,i-22):i+len(token)+22].strip()
    return clean, hits

def summary(hits):
    return dict(ERROR=sum(h["severity"]=="ERROR" for h in hits),
                WARN=sum(h["severity"]=="WARN" for h in hits),
                counts=dict(Counter(h["category"] for h in hits)), hits=hits)

def inspect(root, patterns, packing=False):
    items, hits, sources, mapping = {}, [], {}, {}
    for i,(name,f) in enumerate(tree(root).items()):
        data = f.read_bytes()
        sources[name] = sha(data)
        _, nh = transform(name,name,patterns)
        target = ("anonymous_%04d"%i+f.suffix) if nh else name
        for h in nh:
            h.update(line=0,context="[FILENAME]")
        need(target.casefold() not in {x.casefold() for x in (*items,*([MAN,*REPORTS] if packing else []))}, "reserved or duplicate name")
        clean, found = transform(data.decode(),name,patterns)
        hits.extend(nh+found)
        items[target] = clean.encode()
        mapping[name]=target
    return items,sources,mapping,summary(hits)

def markdown(report):
    lines = ["# Blind scan", "ERROR={ERROR} WARN={WARN}".format(**report)]
    lines += [f"{k}: {v}" for k,v in sorted(report["counts"].items())]
    for h in report["hits"]:
        lines.append("    "+html.escape("{file}:{line} {severity} {category} {context}".format(**h)))
    return "\n\n".join(lines)+"\n"

def scan(root, patterns):
    return inspect(root,patterns)[3]

def build(src, patterns):
    items,sources,mapping,report = inspect(src,patterns,True)
    need(items,"no supported texts")
    md = "# Blind submission\n\nRescan: PASS (ERROR=0)\n\n" + "\n".join(
        f"- {k}: {report['counts'].get(k,0)}" for k in LABEL)+"\n"
    items["blind_report.md"] = md.encode()
    items["blind_report.html"] = ("""<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Blind submission</title><style>body{font:18px system-ui;margin:4em}
@media print{body{margin:0;color:black}}</style><pre>"""+html.escape(md)+"</pre>").encode()
    info = dict(version=VERSION, rules_sha256=sha(encode({k:p.pattern for k,p in patterns.items()})),
                source={mapping[n]:v for n,v in sources.items()},
                source_path_sha256={mapping[n]:sha(n.encode()) for n in sources},
                outputs={k:sha(v) for k,v in items.items()},counts=report["counts"])
    return items,info

def seal(info, report):
    need(report["ERROR"]==0,"residual ERROR")
    meta = dict(info,rescan=dict(passed=True,ERROR=0,WARN=report["WARN"]))
    return encode(dict(meta, checksum=sha(encode(meta))))

def manifest(root):
    raw = safe(root/MAN).read_bytes()
    m = json.loads(raw)
    check = m.pop("checksum")
    need(check==sha(encode(m)) and raw==encode(dict(m,checksum=check)))
    need(m["version"]==VERSION and m["rescan"]["passed"] is True and m["rescan"]["ERROR"]==0)
    need(set(m["source_path_sha256"])==set(m["source"]))
    need(set(m["outputs"])==set(m["source"])|REPORTS and not set(m["source"]) & REPORTS)
    for name,digest in m["outputs"].items():
        p=Path(name)
        need(not p.anchor and p.as_posix()==name and p.name.casefold()!=MAN
             and (p.suffix.lower() in EXT or name in REPORTS) and re.fullmatch("[0-9a-f]{64}",digest))
        safe(root/p)
    return m

def checked(root):
    m = manifest(root)
    files = tree(root,True)
    need(set(files)==set(m["outputs"])|{MAN},"file set changed")
    for n,h in m["outputs"].items():
        need(sha(files[n].read_bytes())==h,"modified output")
    return m

def separate(a,b):
    need(not a.is_relative_to(b) and not b.is_relative_to(a),"overlapping roots")

def verify(src,dst,patterns):
    separate(src,dst)
    checked(dst)
    _,info=build(src,patterns)
    report=scan(dst,patterns)
    need((dst/MAN).read_bytes()==seal(info,report),"source, rules or manifest changed")
    return report

def move(source,target):
    # Windows may transiently lock a just-created directory.
    import time
    for delay in (0.03,0.08,0.2,0.4,None):
        try:
            return source.rename(target)
        except PermissionError as exc:
            if delay is None or getattr(exc,"winerror",None)!=5:
                raise
            time.sleep(delay)

def bundle(src,dst,patterns,force=False):
    separate(src,dst)
    safe(dst)
    need(dst!=ROOT and (not dst.exists() or dst.is_dir()),"invalid destination")
    if dst.exists() and any(dst.iterdir()):
        need(force,"nonempty output")
        checked(dst)
    items,info=build(src,patterns)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage=Path(tmp)/"new"
        stage.mkdir()
        for n,data in items.items():
            f=safe(stage/n)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        report=scan(stage,patterns)
        (stage/MAN).write_bytes(seal(info,report))
        backup=Path(tmp)/"old"
        if dst.exists():
            if any(dst.iterdir()):
                need(force)
                checked(dst)
                expected={p for f in tree(dst,True).values() for p in f.parents}
                need(all(d in expected for d in dst.rglob("*") if d.is_dir()),"extra directory")
            move(dst,backup)
        try:
            move(stage,dst)
            return verify(src,dst,patterns)
        except BaseException:
            if dst.exists():
                move(dst,stage)
            if backup.exists():
                move(backup,dst)
            raise

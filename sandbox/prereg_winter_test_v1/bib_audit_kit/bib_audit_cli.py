"""Local bibliography audit, normalization and field-level comparison."""
import sys
sys.dont_write_bytecode = True
import bib_parser as bp
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import unicodedata

KIT = Path(__file__).absolute().parent
ROOT = KIT.parents[2]
MAN = "bib_manifest.json"
FILES = {
    "audit": ("bib_audit_report.json", "bib_audit_report.md"),
    "normalize": ("normalized.bib", "references_gbt7714.txt"),
    "diff": ("bib_diff.json", "bib_diff.md"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe(value, write=False):
    p = Path(value)
    require(".." not in p.parts and not (p.anchor and not p.is_absolute()), "unsafe path")
    p = p.absolute()
    base = KIT if write else ROOT
    require(p.is_relative_to(base), "outside permitted root")
    require(not any(part.lower() == "test" for part in p.relative_to(ROOT).parts), "restricted path")
    for item in [*reversed(p.parents), p]:
        if item.anchor == str(item):
            continue
        n = item.name
        require(not (":" in n or n.endswith((" ", ".")) or item.is_reserved() or "~" in n), "ambiguous path")
        require(not re.fullmatch(r"(?i)(?:test|held[-_ ]?out.*|\.git|\.aws)", n), "restricted path")
        require(not item.is_symlink(), "symlink")
        try:
            s = item.lstat()
        except FileNotFoundError:
            continue
        require(not getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT, "reparse point")
        require(stat.S_ISDIR(s.st_mode) or (stat.S_ISREG(s.st_mode) and s.st_nlink == 1), "unsafe file")
    return p


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def managed(out):
    path = safe(out/MAN, True)
    raw = path.read_bytes()
    info = json.loads(raw)
    require(isinstance(info, dict) and dump(info).encode() == raw, "manifest serialization")
    checksum = info.pop("checksum", None)
    require(checksum == sha(dump(info).encode()), "manifest checksum")
    mode = info["command"]
    files = info["outputs"]
    require(isinstance(files, dict) and set(files) == set(FILES[mode]), "unexpected outputs")
    require(info["directory"] == out.relative_to(ROOT).as_posix(), "manifest location")
    for name, digest in files.items():
        safe(out/name, True)
        require(re.fullmatch("[0-9a-f]{64}", digest), "bad digest")
    return info


def publish(out, mode, inputs, strings, force):
    out = safe(out, True)
    paths = [safe(out/name, True) for name in (*FILES[mode], MAN)]
    require(not set(paths).intersection(inputs), "input/output collision")
    exists = any(p.exists() for p in paths)
    if exists:
        require(force, "output exists")
        old = managed(out)
        require(old["command"] == mode, "different manifest")
        for name, digest in old["outputs"].items():
            require(sha((out/name).read_bytes()) == digest, "modified output")
    data = {name: text.encode("utf8") for name, text in zip(FILES[mode], strings, strict=True)}
    info = dict(command=mode, directory=out.relative_to(ROOT).as_posix(),
                inputs={p.relative_to(ROOT).as_posix():sha(b) for p,b in inputs.items()},
                outputs={n:sha(b) for n,b in data.items()})
    info["checksum"] = sha(dump(info).encode())
    data[MAN] = dump(info).encode()
    out.mkdir(parents=True, exist_ok=True)
    for name, raw in data.items():
        with safe(out/name, True).open("wb" if exists else "xb") as f:
            f.write(raw)


def compare(old, new):
    def index(entries):
        rows = {}
        for kind, key, fields, _, _ in entries:
            require(key not in rows, "ambiguous duplicate key: "+key)
            rows[key] = dict(fields, **{"@type":kind})
        return rows
    a, b = index(old), index(new)
    changes = {}
    for k in sorted(a.keys() & b.keys()):
        if a[k] != b[k]:
            changes[k] = {n:dict(old=a[k].get(n), new=b[k].get(n))
                          for n in sorted(a[k].keys() | b[k].keys()) if a[k].get(n) != b[k].get(n)}
    return dict(added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()), changed=changes)


def run(args):
    inputs = {}

    def read(value, suffixes=(".bib",)):
        p = safe(value)
        require(p.suffix.lower() in suffixes, "bad extension")
        inputs[p] = p.read_bytes()
        return unicodedata.normalize("NFC", inputs[p].decode("utf-8-sig")).replace("\r\n", "\n").replace("\r", "\n")

    def parse(value):
        return bp.Parser(read(value)).parse()

    mode = args.command
    status = 0
    if mode == "diff":
        result = compare(parse(args.old), parse(args.new))
        title = "版本差异"
    else:
        entries = parse(args.bib)
        if mode == "audit":
            drafts = {safe(d).relative_to(ROOT).as_posix():read(d, (".tex", ".md")) for d in args.draft}
            issues = bp.audit(entries, safe(args.bib).relative_to(ROOT).as_posix(), drafts, args.check_geo_boundary)
            result = {"issues":issues, "entries":len(entries), "drafts":len(drafts)}
            for level in ("ERROR", "WARN"):
                result[level] = sum(x["level"] == level for x in issues)
            status = int(bool(result["ERROR"]))
            title = "参考文献体检"
        else:
            strings = bp.normalize(entries)
    label = "合成演练数据（SYNTHETIC）" if any(b"SYNTHETIC" in b for b in inputs.values()) else "离线格式检查"
    if mode != "normalize":
        result["label"] = label
        md = f"# {title}｜{label}\n\n"
        if mode == "audit":
            md += f"ERROR: {result['ERROR']}，WARN: {result['WARN']}\n\n"
            for x in issues:
                md += "- {level} {rule}：{file}:{line}，{key} {detail}\n".format(**x).rstrip()+"\n"
        else:
            for field, heading in zip(("added","removed","changed"), ("新增","删除","变更")):
                md += f"## {heading}\n\n~~~json\n{dump(result[field])}~~~\n\n"
        strings = dump(result), md
    elif "SYNTHETIC" in label:
        strings = "% "+label+"\n"+strings[0], label+"\n"+strings[1]
    publish(args.out, mode, inputs, strings, args.force)
    print(mode, label, "exit", status, "socket", len(bp.SOCKETS), "API=0 ¥0.00")
    return status


def main(argv=None):
    cli = argparse.ArgumentParser()
    subs = cli.add_subparsers(dest="command", required=True)
    for mode in FILES:
        p = subs.add_parser(mode)
        p.add_argument("--out", required=True)
        p.add_argument("--force", action="store_true")
        for option in (["old", "new"] if mode == "diff" else ["bib"]):
            p.add_argument("--"+option, required=True)
        if mode == "audit":
            p.add_argument("--draft", nargs="+", action="extend", default=[])
            p.add_argument("--check-geo-boundary", action="store_true")
    try:
        return run(cli.parse_args(argv))
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        print("拒绝:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

"""PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"""
from snapshot import ROOT, events
import argparse
from hashlib import sha256
from html import escape
import json
import stat
import sys
from provenance_auditor import example, COLUMNS, SCOPE, STANDARD

OUT = ROOT / "example" / "out"
LABELS = "来源 状态 一行单位 字段与单位 连接键 许可 使用边界 字段反例 降档方案 分母".split()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def tex(s):
    special = {c: "\\" + c for c in "_%#$&{}"}
    special.update({"×": r"\(\times\)", "\\": r"\textbackslash{}"})
    return "".join(special.get(c, c) for c in s)


def render():
    data = example()
    title = "第五课 B 路线｜五级来源核查账本"
    intro = [title, SCOPE, STANDARD, data["plan"], " → ".join(data["states"]),
             "合成反例（预期拦截）：" + " · ".join(data["synthetic_negative_controls"])]
    md = ["# " + title, *intro[1:]]
    latex = ["% " + SCOPE, "% " + STANDARD, r"\section*{" + tex(title) + "}",
             *(tex(s) + r"\par" for s in intro[1:])]
    html = ["""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'; object-src 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">""",
            f"<title>{title}</title></head><body><main><h1>{title}</h1>",
            *(f"<p>{escape(s)}</p>" for s in intro[1:])]
    for d in data["sources"]:
        name = d["name"]
        md.append("## " + name)
        html.append(f"<section><h2>{escape(name)}</h2><dl>")
        latex.append(r"\subsection*{" + tex(name) + "}")
        for label, key in list(zip(LABELS, COLUMNS, strict=True))[1:]:
            value = d[key]
            if isinstance(value, dict):
                value = "；".join(f"{k}（{v}）" for k, v in value.items())
            if isinstance(value, list):
                value = " + ".join(value)
            md.append(f"- **{label}**：{value}")
            latex.append(tex(label + "：" + value) + r"\par")
            html.append(f"<dt><strong>{label}</strong></dt><dd>{escape(value)}</dd>")
        html.append("</dl></section>")
    html.append("</main></body></html>")
    files = {"provenance_summary.json": encode(data)}
    for name, lines in (("ledger.md", md), ("ledger.tex", latex), ("report.html", html)):
        files["provenance_" + name] = ("\n".join(lines) + "\n").encode()
    manifest = dict(scope=SCOPE, files={k:dict(bytes=len(v), sha256=sha256(v).hexdigest())
                                       for k,v in files.items()})
    manifest["self_sha256"] = sha256(encode(manifest)).hexdigest()
    files["provenance_manifest.json"] = encode(manifest)
    return files


def present(p, directory=False):
    try:
        info = p.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("linked path: " + str(p))
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("not directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("unsafe file: " + str(p))
    return True


def execute(action, force=False, dry=False):
    for p in [*reversed(OUT.parents), OUT]:
        present(p, True)
    expected = {OUT/name: b for name, b in render().items()}
    found = [p for p in expected if present(p)]
    if found or action != "build":
        if len(found) != len(expected) or any(p.read_bytes() != expected[p] for p in found):
            raise ValueError("missing or altered artifact")
        if action == "build" and not force:
            raise ValueError("already built")
    if action == "rollback" and not dry:
        for p in found:
            p.unlink()
    elif action == "build" and found:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=OUT) as temp:
            for p, content in expected.items():
                staged = OUT / temp / p.name
                with staged.open("xb") as f:
                    f.write(content)
                if staged.read_bytes() != content or not present(p) or p.read_bytes() != content:
                    raise ValueError("changed during rebuild")
                staged.replace(p)
                if p.read_bytes() != content:
                    raise IOError("rebuild mismatch")
    elif action == "build" and not found:
        OUT.mkdir(parents=True, exist_ok=True)
        created = []
        try:
            for p, content in expected.items():
                with p.open("xb") as f:
                    created.append(p)
                    f.write(content)
                if p.read_bytes() != content:
                    raise IOError("write mismatch")
        except Exception:
            for p in created:
                if present(p):
                    p.unlink()
            raise
    print(SCOPE, action, "dry-run" if dry else "OK", len(expected))


def main(argv=None, rollback=False):
    parser = argparse.ArgumentParser()
    if rollback:
        parser.add_argument("--dry-run", action="store_true")
        parser.set_defaults(action="rollback", force=False)
    else:
        parser.add_argument("action", choices=["build", "verify"])
        parser.add_argument("--force", action="store_true")
        parser.set_defaults(dry_run=False)
    args = parser.parse_args(argv)
    try:
        if args.force and args.action != "build":
            raise ValueError("force requires build")
        execute(args.action, args.force, args.dry_run)
        return 0
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

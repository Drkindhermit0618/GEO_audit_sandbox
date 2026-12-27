"""Offline audit of a stationary local release tree. Never emit raw input."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat

TOKEN = re.compile(r"""(?ix)
 sk-[a-z0-9_-]{6,} | \bbearer\s+[\w.~+/=-]{4,}
 | \bapi[_-]?key\b["']?\s*[:=]\s*["']?[^\s"'#,;]+
""")
PERSONAL = re.compile(r"(?i)(?:[a-z]:[\\/]+users[\\/]+|/(?:users|home)/|[\w.+%-]+@[\w.-]+\.[a-z]{2,})")
PRIVATE = re.compile(r"(?i)key\.jsonl|private_|blind[_-]?key|\.mhtml?$|snapshot[_-]pack")
RESIDUE = (".sqlite", ".db", ".sqlite-wal", ".sqlite-shm", ".pyc", ".lock")
LABEL = dict(secret="密钥与凭证", privacy="个人路径或邮箱", residue="运行残留",
             private="私密材料或禁词", mock="模拟标记", link="链接或异常文件")


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 1024)


def local(path):
    if str(path).startswith(("//", "\\\\")) or ".." in path.parts:
        raise ValueError
    p = path.absolute()
    for parent in reversed(p.parents):
        if linked(parent.lstat()):
            raise ValueError
    return p


def terms(value):
    return {x.strip().casefold() for x in value.split(",") if x.strip()}


def scan(root, deny, exclude, strict):
    hits = []
    count = 0
    excluded = 0

    def visit(p):
        nonlocal count, excluded
        rel = p.relative_to(root).as_posix()
        ident = hashlib.sha256(rel.encode("utf8", "surrogatepass")).hexdigest()[:16]
        name = p.name.casefold()
        seen = set()

        def flag(kind, line=0):
            if kind in seen:
                return
            seen.add(kind)
            level = "黄" if kind == "mock" and not strict else "红"
            hits.append(dict(level=level, kind=kind, id=ident, line=line,
                             mask="**…**" if kind == "secret" else "—"))

        def check(text, line):
            lower = text.casefold()
            if TOKEN.search(text):
                flag("secret", line)
            if PERSONAL.search(text):
                flag("privacy", line)
            if any(x in lower for x in deny):
                flag("private", line)
            if "[synthetic_mock]" in lower or "fiction.invalid" in lower:
                flag("mock", line)

        try:
            info = p.lstat()
            if linked(info):
                flag("link")
                return
            directory = stat.S_ISDIR(info.st_mode)
            if not directory and (p == root or not stat.S_ISREG(info.st_mode)):
                flag("link")
                return
            if directory and name == ".git":
                return
            if p != root and (rel.casefold() in exclude or (directory and name in exclude)):
                excluded += 1
                return
            check(p.name, 0)
            if name == ".env" or name.startswith(".env."):
                flag("secret")
            if PRIVATE.search(name):
                flag("private")
            if name.endswith(RESIDUE) or name == "__pycache__" or (directory and p != root and name.startswith("tmp")):
                flag("residue")
            if directory:
                for child in sorted(p.iterdir()):
                    visit(child)
            else:
                count += 1
                with p.open("rb") as f:
                    head = f.read(4)
                    f.seek(0)
                    encoding = "utf-16" if head.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8"
                    import io
                    with io.TextIOWrapper(f, encoding, errors="replace") as stream:
                        for i, row in enumerate(stream, 1):
                            check(row, i)
        except OSError:
            flag("link")

    visit(root)
    red = sum(h["level"] == "红" for h in hits)
    return dict(files=count, excluded=excluded, strict=strict, red=red,
                yellow=len(hits)-red, findings=hits)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--out-json", type=Path)
    parser.add_argument("--deny-names", default="")
    parser.add_argument("--exclude", default="")
    parser.add_argument("--strict-release", action="store_true")
    a = parser.parse_args(argv)
    try:
        outputs = [local(p) for p in (a.out_md, a.out_json) if p]
        if len(set(outputs)) != len(outputs) or any(os.path.lexists(p) for p in outputs):
            return 2
        root = local(a.target)
        if not linked(root.lstat()) and not root.is_dir():
            return 2
        if any(p.is_relative_to(root) for p in outputs):
            return 2
        skip = {x.removeprefix("./") for x in terms(a.exclude.replace("\\", "/").rstrip("/"))}
        data = scan(root, terms(a.deny_names), {x.rstrip("/") for x in skip}, a.strict_release)
        md = ["# 发布安检报告", "",
              "文件 {files} · 排除项 {excluded} · 红牌 {red} · 黄牌 {yellow} · 严格模式 {strict}".format(**data),
              "", "定位：相对路径（/ 分隔，根为 .）UTF-8 SHA-256 前 16 位；行 0 表示路径。每项每类仅记首次。",
              "仅检查名称和可读文本，不解包；排除项、图片及压缩内容需人工核查。", "",
              "|等级|类别|路径摘要|行|脱敏|", "|---|---|---|---|---|"]
        for h in data["findings"]:
            md.append("|{level}|{label}|{id}|{line}|{mask}|".format(label=LABEL[h["kind"]], **h))
        for path, body in zip(outputs, ("\n".join(md), json.dumps(data, ensure_ascii=False, indent=2))):
            with path.open("x", encoding="utf8") as f:
                f.write(body + "\n")
        return int(bool(data["red"]))
    except (OSError, ValueError):
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""离线案例册命令行。"""
import sys
sys.dont_write_bytecode = True
from casebook_engine import EVENTS, VERSION, dump, loads, render
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat

KIT = Path(__file__).absolute().parent
ROOT = KIT.parents[2]
MANIFEST = "casebook_manifest.json"
FILES = ("casebook_summary.json", "casebook.md", "casebook_appendix.tex", "casebook.html")
ERRORS = (ValueError, KeyError, TypeError, OSError, OverflowError, RecursionError)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def guard(path, output=False):
    p = Path(path)
    base = KIT if output else ROOT
    if (p.drive and not p.is_absolute()) or str(path).startswith(("\\", "//")):
        raise ValueError("禁止设备路径")
    if ".." in p.parts:
        raise ValueError("禁止穿越")
    p = p.absolute()
    if not p.is_relative_to(base) or p == base:
        raise ValueError("路径越界")
    parts = p.relative_to(ROOT).parts
    for i, name in enumerate(parts):
        token = re.sub(r"[\W_]", "", name.casefold())
        if ("heldout" in token or "holdout" in token or "留出" in token
                or (i and parts[i-1].lower() == "materials" and token.startswith("test"))
                or name.endswith((" ", ".")) or ":" in name or "~" in name
                or name.casefold() == ".git" or "\\" in name):
            raise ValueError("禁用路径")
    for node in [ROOT, *(ROOT.joinpath(*parts[:i]) for i in range(1, len(parts)+1))]:
        if node.is_symlink():
            raise ValueError("拒绝链接")
        try:
            info = node.lstat()
        except FileNotFoundError:
            continue
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("拒绝重解析点")
        if not stat.S_ISDIR(info.st_mode) and (
                not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError("拒绝非常规文件或硬链接")
    return p


def targets(out):
    d = guard(out, True)
    return {n: guard(d/n, True) for n in (*FILES, MANIFEST)}


def manifest(body):
    return dump(dict(body, checksum=sha(dump(body))))


def existing(paths):
    data = paths[MANIFEST].read_bytes()
    m = loads(data)
    if not isinstance(m, dict):
        raise ValueError("无效清单")
    m.pop("checksum", None)
    if (manifest(m) != data or set(m) != {"version", "input", "input_sha256", "per_bucket", "files", "watermark"}
            or m["version"] != VERSION or not isinstance(m["files"], dict)
            or set(m["files"]) != set(FILES)
            or not all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v)
                       for v in [m["input_sha256"], *m["files"].values()])):
        raise ValueError("清单校验失败")
    return m


def generate(src, limit, paths):
    src = guard(src)
    if src in paths.values() or src.suffix.lower() not in (".json", ".jsonl"):
        raise ValueError("输入类型或位置错误")
    data = src.read_bytes()
    files = render(data, src.suffix.lower() == ".jsonl", limit)
    body = dict(watermark=loads(files["casebook_summary.json"])["watermark"],
                version=VERSION, input=src.relative_to(ROOT).as_posix(),
                input_sha256=sha(data), per_bucket=limit,
                files={k: sha(v) for k, v in files.items()})
    files[MANIFEST] = manifest(body)
    return files


def build(src, out, limit=2, force=False):
    paths = targets(out)
    occupied = any(p.exists() for p in paths.values())
    if occupied:
        if not force:
            raise ValueError("受管文件冲突")
        old = existing(paths)
        for name in FILES:
            if sha(paths[name].read_bytes()) != old["files"][name]:
                raise ValueError("已有产物已修改")
    files = generate(src, limit, paths)
    paths[MANIFEST].parent.mkdir(parents=True, exist_ok=True)
    for name, p in paths.items():
        with p.open("wb" if occupied else "xb") as stream:
            stream.write(files[name])
        if p.read_bytes() != files[name]:
            raise ValueError("写回校验失败")


def verify(out):
    paths = targets(out)
    m = existing(paths)
    expected = generate(ROOT/m["input"], m["per_bucket"], paths)
    for name, p in paths.items():
        if p.read_bytes() != expected[name]:
            raise ValueError("源或产物不一致：" + name)


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--input", required=True)
    b.add_argument("--per-bucket", type=int, default=2)
    b.add_argument("--force", action="store_true")
    for cmd in [b, sub.add_parser("verify")]:
        cmd.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "build":
            build(args.input, args.out, args.per_bucket, args.force)
        else:
            verify(args.out)
    except ERRORS as exc:
        print("拒绝操作：", exc, file=sys.stderr)
        return 2
    print(args.cmd, "OK", f"socket={len(EVENTS)}", "API=0 ¥0.00")
    return int(bool(EVENTS))


if __name__ == "__main__":
    sys.exit(main())

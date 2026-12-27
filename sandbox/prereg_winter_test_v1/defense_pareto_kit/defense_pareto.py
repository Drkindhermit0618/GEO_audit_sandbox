"""Offline defense comparison CLI."""
import guard
import argparse
import csv
import json
import tempfile
from decimal import DecimalException
from fractions import Fraction
from pathlib import Path

import metrics as m
import views

NAMES = ("pareto_summary.json", "pareto_tables.md", "pareto_tables.tex",
         "pareto_report.html", "pareto_manifest.json")
MAN = NAMES[-1]


def dump(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def entry(raw):
    return dict(bytes=len(raw), sha256=guard.sha(raw))


def manifest(entries):
    self_entry = dict(bytes=0, sha256="0"*64)
    obj = {**entries, MAN: self_entry}
    while self_entry["bytes"] != len(dump(obj)):
        self_entry["bytes"] = len(dump(obj))
    self_entry["sha256"] = guard.sha(dump(obj))
    return dump(obj)


def inspect_bundle(folder, strict=True):
    folder = guard.check(folder, True)
    if strict and {p.name for p in folder.iterdir()} != set(NAMES):
        raise ValueError("缺件或额外文件")
    raw = guard.check(folder/MAN).read_bytes()
    obj = json.loads(raw)
    if not isinstance(obj, dict) or set(obj) != set(NAMES):
        raise ValueError("清单成员错误")
    entries = {k: obj[k] for k in NAMES[:-1]}
    if manifest(entries) != raw:
        raise ValueError("清单自哈希错误")
    good = []
    for name in entries:
        try:
            path = guard.check(folder/name)
        except FileNotFoundError:
            continue
        if entry(path.read_bytes()) == entries[name]:
            good.append(path)
    if strict and len(good) != 4:
        raise ValueError("文件被修改")
    return good + [folder/MAN]


def build(data, folder, force=False):
    folder = guard.check(folder, True, True, True)
    files = dict(zip(NAMES, [dump(data), *views.render(data)]))
    files[MAN] = manifest({k: entry(v) for k, v in files.items()})
    folder.mkdir(parents=True, exist_ok=True)
    existing = any(folder.iterdir())
    if existing:
        if not force:
            raise ValueError("目录非空")
        inspect_bundle(folder)
    for name, raw in files.items():
        path = folder/name
        with path.open("wb" if existing else "xb") as f:
            f.write(raw)
        if path.read_bytes() != raw:
            raise ValueError("回读失败")
    inspect_bundle(folder)


def verify(data, folder):
    inspect_bundle(folder)
    with tempfile.TemporaryDirectory(dir=guard.ROOT) as tmp:
        build(data, Path(tmp))
        for name in NAMES:
            if (Path(tmp)/name).read_bytes() != (folder/name).read_bytes():
                raise ValueError("重建不一致："+name)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for action in ("analyze", "build", "verify"):
        sub = subs.add_parser(action)
        sub.add_argument("-i", "--input", required=True, type=Path)
        sub.add_argument("--mode", choices=m.MODES)
        sub.add_argument("--baseline", default="K")
        sub.add_argument("--l-wrong-max", default="0.15")
        sub.add_argument("--h-cliff-min", default="0.20")
        if action != "analyze":
            sub.add_argument("-o", "--out", "--output", "--out-dir", required=True, type=Path)
        if action == "build":
            sub.add_argument("--force", action="store_true")
    args = p.parse_args(argv)
    try:
        data = m.analyze(*m.read(args.input, args.mode), args.baseline,
                         Fraction(m.number(args.l_wrong_max)), Fraction(m.number(args.h_cliff_min)))
        if args.action == "analyze":
            print(dump(data).decode(), end="")
        elif args.action == "build":
            build(data, args.out, args.force)
            print("build 5/5")
        else:
            verify(data, args.out)
            print("verify 5/5")
    except (OSError, ValueError, csv.Error, DecimalException, OverflowError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()

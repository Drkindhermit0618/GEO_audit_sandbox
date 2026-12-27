"""Run python -B card_cli.py {audit,build,verify} --help."""
import sys
sys.dont_write_bytecode = True
import card_engine as e
import argparse


def managed(out):
    raw = e.safe(out/e.MAN).read_bytes()
    m = e.load(raw)
    if not isinstance(m, dict) or set(m) != {"checksum","version","mode","source_sha256","files"}:
        raise ValueError("manifest fields")
    checksum = m.pop("checksum")
    files = m["files"]
    if (checksum != e.sha(e.encode(m)) or m["version"] != e.VERSION or m["mode"] not in e.MODES
            or not isinstance(files,dict) or set(files) != e.FILES
            or not all(isinstance(x,str) and e.re.fullmatch("[0-9a-f]{64}",x)
                       for x in [m["source_sha256"],*files.values()])
            or raw != e.encode(dict(m,checksum=checksum))):
        raise ValueError("invalid manifest")
    return files


def target(path):
    out = e.safe(path)
    if out == e.ROOT or (out.exists() and not out.is_dir()):
        raise ValueError("output directory")
    return out


def match(out, files):
    if {p.name for p in out.iterdir()} != e.FILES | {e.MAN}:
        raise ValueError("file inventory")
    for name, digest in files.items():
        if e.sha(e.safe(out/name).read_bytes()) != digest:
            raise ValueError("digest mismatch")


def run(a):
    spec = e.safe(a.spec_json)
    raw = spec.read_bytes()
    try:
        s = e.load(raw)
        report = e.audit(s)
    except ValueError:
        report = e.audit({})
        report["issues"].append(dict(level="ERROR",code="invalid_json"))
    if a.command == "audit":
        j, m = e.safe(a.report_json), e.safe(a.report_md)
        if (j.suffix != ".json" or m.suffix != ".md" or j.name.lower() == e.MAN
                or any(x.exists() for x in (j,m))):
            raise ValueError("new reports only")
        lines = ["# "+report["mode"]+" · "+("OK" if report["ok"] else "ERROR"),
                 str(report["counts"]), "投稿前待补清单："+str(report["pending"])]
        lines.extend("- {level} {code}".format(**x) for x in report["issues"])
        for path,data in ((j,e.encode(report)),(m,("\n\n".join(lines)+"\n").encode())):
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
    if not report["ok"]:
        print("ERROR",report["issues"])
        return 3
    if a.command == "audit":
        print(report)
        return 0
    out = target(a.output_dir)
    files = e.build_bytes(raw,s,report)
    if a.command == "verify":
        match(out,managed(out))
        for n, expected in files.items():
            if e.safe(out/n).read_bytes() != expected:
                raise ValueError("rebuild mismatch")
    else:
        busy = out.exists() and any(out.iterdir())
        if busy:
            if not a.force or out in spec.parents:
                raise ValueError("nonempty")
            match(out,managed(out))
        out.mkdir(parents=True,exist_ok=True)
        for n,data in files.items():
            with e.safe(out/n).open("wb" if busy else "xb") as f:
                f.write(data)
    print(a.command,"OK",report["counts"])
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command",required=True)
    for op in ("audit","build","verify"):
        p = sub.add_parser(op)
        p.add_argument("--spec-json",required=True)
        if op == "audit":
            p.add_argument("--report-json",required=True)
            p.add_argument("--report-md",required=True)
        else:
            p.add_argument("--output-dir",required=True)
        if op == "build":
            p.add_argument("--force",action="store_true")
    try:
        return run(parser.parse_args(argv))
    except (OSError,ValueError,RecursionError) as exc:
        print("REJECT",type(exc).__name__)
        return 2


if __name__ == "__main__":
    sys.exit(main())

"""CLI: inspect, plan-resume, verify, rollback."""
import sys
sys.dont_write_bytecode = True
import checkpoint_engine as e
import argparse
from decimal import DecimalException, localcontext


def write(path, data, replace=False):
    e.safe(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb" if replace else "xb") as stream:
        stream.write(data)
    e.check(path.read_bytes() == data, "readback failed")


def execute(a):
    if a.cmd == "rollback":
        out = e.safe(a.output_dir)
        paths = e.managed(out, strict=False)
        for p in paths:
            print("would remove" if a.dry_run else "remove", p.name)
            if not a.dry_run:
                p.unlink()
        return 0
    grid, logs = e.safe(a.grid_json), e.safe(a.logs_dir)
    if a.cmd == "inspect":
        reports = [e.safe(a.report_json), e.safe(a.report_md)]
        e.separate(grid, logs, *reports)
        e.check(not any(p.exists() for p in reports), "report exists")
    else:
        out = e.safe(a.output_dir)
        e.separate(grid, logs, out)
        if a.cmd == "plan-resume" and out.exists() and any(out.iterdir()):
            e.check(a.force, "output not empty")
            e.managed(out)
    result = e.scan(grid, logs)
    s = result[0]
    if a.cmd == "inspect":
        write(reports[0], e.encode(s))
        write(reports[1], e.dashboard(s)[0])
    elif a.cmd == "verify":
        e.managed(out)
        for name, data in e.bundle(result).items():
            raw = (out/name).read_bytes()
            e.check(e.sha(raw) == e.sha(data) and raw == data, "replay mismatch: "+name)
    elif s["safe_to_resume"]:
        for name, data in e.bundle(result).items():
            write(out/name, data, a.force)
    print(a.cmd, s["data_mode"], s["counts"], "CNY", s["projected_cny"])
    return 0 if s["safe_to_resume"] else 3


def main(argv=None):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("inspect","plan-resume","verify","rollback"):
        p = sub.add_parser(cmd, allow_abbrev=False)
        if cmd != "rollback":
            p.add_argument("--grid-json", required=True)
            p.add_argument("--logs-dir", required=True)
        if cmd == "inspect":
            p.add_argument("--report-json", required=True)
            p.add_argument("--report-md", required=True)
        else:
            p.add_argument("--output-dir", required=True)
        if cmd == "plan-resume":
            p.add_argument("--force", action="store_true")
        if cmd == "rollback":
            p.add_argument("--dry-run", action="store_true")
    try:
        with localcontext() as ctx:
            ctx.prec = 128
            return execute(parser.parse_args(argv))
    except (OSError, ValueError, KeyError, TypeError, AttributeError,
            DecimalException, RecursionError, OverflowError) as exc:
        print("error:", exc, file=sys.stderr)
        return 2
    finally:
        print("socket.events:", len(e.events), "API=0 CNY=0.00")


if __name__ == "__main__":
    sys.exit(main())

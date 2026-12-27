"""Remove only verified bibliography outputs; never remove directories."""
import sys
sys.dont_write_bytecode = True
import bib_audit_cli as cli
import argparse


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        out = cli.safe(args.out, True)
        info = cli.managed(out)
        keep = False
        for name, digest in info["outputs"].items():
            path = cli.safe(out/name, True)
            if not path.exists():
                continue
            if cli.sha(path.read_bytes()) != digest:
                print("preserve", path)
                keep = True
                continue
            print("would remove" if args.dry_run else "remove", path)
            if not args.dry_run:
                path.unlink()
        if not keep and not args.dry_run:
            (out/cli.MAN).unlink()
        return 0
    except (ValueError, KeyError, TypeError, OSError, RecursionError) as exc:
        print("拒绝:", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

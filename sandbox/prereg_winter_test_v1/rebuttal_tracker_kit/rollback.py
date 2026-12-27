from storage import inspect, safe
import argparse
import sys


def main(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    try:
        for path in inspect(args.out_dir, strict=False):
            print("预览" if args.dry_run else "删除", path)
            if not args.dry_run:
                safe(path).unlink()
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

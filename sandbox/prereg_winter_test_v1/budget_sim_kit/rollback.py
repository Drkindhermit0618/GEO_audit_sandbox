"""仅清理本工具登记且摘要仍匹配的产物。"""
import sys
sys.dont_write_bytecode = True
import argparse
from budget_sim_cli import folder, owned, sha, safe, MANIFEST


def main(argv=None):
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument("--out", required=True)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    try:
        dest = folder(args.out)
        _, files = owned(dest)
        keep = False
        for name, h in files.items():
            f = safe(dest/name)
            if not f.exists():
                continue
            if sha(f) != h:
                print("保留人工改动", name)
                keep = True
                continue
            print("将删除" if args.dry_run else "删除",name)
            if not args.dry_run:
                f.unlink()
        if not keep and not args.dry_run:
            safe(dest/MANIFEST).unlink()
            if not any(dest.iterdir()):
                dest.rmdir()
        return 0
    except (OSError,ValueError) as e:
        print(e,file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

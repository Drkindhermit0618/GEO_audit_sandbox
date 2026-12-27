"""只清理固定白名单且清单哈希匹配的产物。"""
import sys
sys.dont_write_bytecode = True
from casebook_cli import argparse, targets, existing, sha, FILES, MANIFEST, ERRORS, EVENTS


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        paths = targets(args.out)
        m = existing(paths)
        for name in (*FILES, MANIFEST):
            p = paths[name]
            if name != MANIFEST and (not p.exists() or sha(p.read_bytes()) != m["files"][name]):
                print("保留或缺失", name)
                continue
            print("拟清理" if args.dry_run else "清理", name)
            if not args.dry_run:
                p.unlink()
        return int(bool(EVENTS))
    except ERRORS as exc:
        print("拒绝操作：", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

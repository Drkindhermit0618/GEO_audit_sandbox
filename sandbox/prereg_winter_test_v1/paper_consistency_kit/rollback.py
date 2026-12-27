"""只清理校验通过的自动产物，不删除目录。"""
import sys
sys.dont_write_bytecode = True
import argparse
from consistency_cli import safe, owned, sha, MAN


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--dry-run", action="store_true")
    a = parser.parse_args(argv)
    try:
        root = safe(a.out_dir)
        files = owned(root)
        for name, digest in files.items():
            p = safe(root / name)
            if not p.exists():
                continue
            if sha(p.read_bytes()) != digest:
                print("保留人工修改", p)
                continue
            print("拟删除" if a.dry_run else "删除", p)
            if not a.dry_run:
                p.unlink()
        if not a.dry_run:
            safe(root / MAN).unlink()
        return 0
    except (ValueError, KeyError, TypeError, OSError) as e:
        print("拒绝：", e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

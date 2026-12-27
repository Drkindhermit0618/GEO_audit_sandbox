"""按清单清理，不递归，不删除目录。"""
import sys
sys.dont_write_bytecode = True
import briefing_cli as b


def main(argv=None):
    parser = b.argparse.ArgumentParser()
    parser.add_argument("--out", "--output", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        folder = b.checked(args.out)
        info = b.inventory(folder)
        for name, digest in info["outputs"].items():
            p = b.checked(folder/name)
            if not p.exists():
                continue
            if b.sha(p.read_bytes()) != digest:
                print("保留手工编辑", p)
                continue
            print("预览" if args.dry_run else "清理", p, digest)
            if not args.dry_run:
                p.unlink()
        if not args.dry_run:
            b.inventory(folder)
            (folder/b.MAN).unlink()
        print("socket=%d API=0 ¥0.00" % len(b.EVENTS))
        return int(bool(b.EVENTS))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        print("拒绝：", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

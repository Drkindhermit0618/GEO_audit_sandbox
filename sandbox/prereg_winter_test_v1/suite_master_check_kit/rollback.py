"""仅回收清单中摘要仍匹配的本包报告。"""
import sys
sys.dont_write_bytecode = True
import master_check_cli as m


def main(argv=None):
    p = m.argparse.ArgumentParser()
    p.add_argument("--report-dir", required=True)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    try:
        d = m.safe(a.report_dir)
        hashes = m.owned(d)
        targets = []
        for name, h in hashes.items():
            f = d/name
            if f.is_file() and m.sha(f.read_bytes()) == h:
                targets.append(f)
            else:
                print("保留或已缺失", name)
        for f in targets+[d/m.MAN]:
            print("拟删除" if a.dry_run else "删除", f.name)
            if not a.dry_run:
                f.unlink()
        return int(bool(m.events))
    except m.ERRORS as exc:
        print("拒绝：", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

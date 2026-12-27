"""Remove only matching managed files; never remove directories."""
import guard
import argparse
from pathlib import Path
from defense_pareto import inspect_bundle


def rollback(path, dry=False):
    folder = guard.check(path, True, write=True)
    plan = inspect_bundle(folder, strict=False)
    for p in plan:
        print("计划删除" if dry else "删除", p.name)
        if not dry:
            p.unlink()
    return len(plan)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--out", "--out-dir", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        rollback(args.out, args.dry_run)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

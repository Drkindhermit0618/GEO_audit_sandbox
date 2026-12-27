"""Remove only verified, unchanged outputs."""
import argparse
import sys
from shortcut_audit import check, verify, MAN


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--dry-run',action='store_true')
    a = p.parse_args(argv)
    try:
        out = check(a.out)
        paths = verify(out,strict=False)
        for path in paths+[out/MAN]:
            print('would delete' if a.dry_run else 'delete',path.name)
            if not a.dry_run:
                path.unlink()
        return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(e,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

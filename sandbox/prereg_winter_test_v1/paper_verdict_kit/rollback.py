"""No deletion unless every managed byte verifies; never enumerate extras."""
import guard
import argparse
import sys
from paper_verdict import OUT, verify


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',default=OUT)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args(argv)
    try:
        folder = guard.check(args.out)
        files = verify(folder)
        for name, content in files.items():
            path = guard.check(folder/name)
            if path.read_bytes() != content:
                raise ValueError('changed during rollback')
            if not args.dry_run:
                path.unlink()
            print('would delete' if args.dry_run else 'deleted',name)
        return 0
    except (ValueError,OSError,RecursionError) as error:
        print('refused:',error,file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

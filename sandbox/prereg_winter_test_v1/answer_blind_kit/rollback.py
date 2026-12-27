"""Remove only unmodified registered outputs. Never descend into directories."""
import sys
sys.dont_write_bytecode = True
import argparse
from answer_blind_tool import MARK, folder, manifest, safe, digest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', default='run')
    parser.add_argument('--dry-run', action='store_true')
    a = parser.parse_args(argv)
    try:
        d = folder(a.run)
        entries = manifest(d)
        paths = [safe(d / name) for name in entries]
        keep = False
        for path in paths:
            if not path.exists():
                continue
            if digest(path.read_bytes()) != entries[path.name]:
                keep = True
                print('preserve modified:', path.name)
                continue
            print('would remove:' if a.dry_run else 'remove:', path.name)
            if not a.dry_run:
                path.unlink()
        if not keep and not a.dry_run:
            (d / MARK).unlink()
        return 0
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print('STOP:', exc, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

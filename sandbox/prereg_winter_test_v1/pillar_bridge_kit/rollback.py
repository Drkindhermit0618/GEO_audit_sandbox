"""All-or-nothing preflight; never recursively remove a directory."""
import argparse
import sys
import bridge


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=bridge.guard.Path,default=bridge.OUT)
    parser.add_argument('--dry-run',action='store_true')
    args = parser.parse_args(argv)
    try:
        files = bridge.verify(args.out)
        for name,path in bridge.targets(args.out).items():
            bridge.require(files[name]==path.read_bytes(),'changed')
            if not args.dry_run:
                path.unlink()
            print('would remove' if args.dry_run else 'removed',name)
        return 0
    except bridge.ERRORS as exc:
        print('拒绝:',exc,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

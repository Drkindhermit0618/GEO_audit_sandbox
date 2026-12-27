"""仅撤销本包清单内哈希未变的报告；不移除目录。"""
from safety import destination, owned, sha, MAN, events
import sys
import argparse


def main(args=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out-dir',required=True)
    p.add_argument('--dry-run',action='store_true')
    a = p.parse_args(args)
    try:
        d = destination(a.out_dir)
        files = owned(d)
        for k,h in files.items():
            if not (d/k).is_file() or sha(d/k)!=h:
                print('保留或已缺失',k)
                continue
            print('预删' if a.dry_run else '删除',k)
            if not a.dry_run:
                (d/k).unlink()
        if not a.dry_run:
            (d/MAN).unlink()
        print('socket.events:',len(events))
        return int(bool(events))
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(e,file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())

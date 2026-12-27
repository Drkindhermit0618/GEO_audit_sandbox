"""Conservative cleanup: no recursive removal, no unlisted targets."""
import sys
sys.dont_write_bytecode = True
import argparse
import domain_mismatch as dm

def rollback(p,dry=False):
    index=dm.inventory(p)
    for f in sorted(p.iterdir()):
        if f.name not in index:
            print("保留外部",repr(f.name))
    for name in dm.NAMES:
        f=p/name
        try:
            same=dm.info(dm.guard.check(f).read_bytes())==index[name]
        except FileNotFoundError:
            print("缺失",name)
            continue
        except (OSError,ValueError):
            print("保留不可验证",name)
            continue
        if not same:
            print("保留已修改",name)
        elif dry:
            print("预演删除",name)
        else:
            f.unlink()
            print("已删除",name)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out","--output","--out-dir","-o",required=True)
    parser.add_argument("--dry-run",action="store_true")
    args=parser.parse_args()
    rollback(dm.output(args.out),args.dry_run)

if __name__=="__main__":
    sys.exit(dm.run(main))

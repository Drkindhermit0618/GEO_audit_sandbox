"""Remove only unchanged manifest entries."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind_engine as e
import argparse

def rollback(root,dry=False):
    m=e.manifest(root)
    keep=[]
    for n,h in m["outputs"].items():
        f=e.safe(root/n)
        if not f.exists():
            continue
        if not f.is_file() or e.sha(f.read_bytes())!=h:
            keep.append(n)
            continue
        print("would remove" if dry else "remove",n)
        if not dry:
            f.unlink()
    if not dry and not keep:
        (root/e.MAN).unlink()
    print("preserved modified:",keep)
    return keep

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--bundle-dir",required=True)
    p.add_argument("--dry-run",action="store_true")
    a=p.parse_args()
    try:
        rollback(e.safe(a.bundle_dir),a.dry_run)
    finally:
        print("socket.events",len(e.events),"API=0 CNY=0.00")

"""Restore one local backup, never a source batch."""
import sys
from workbench import Store, digest


def restore(store, batch, name):
    folder = store.home / "backups" / batch
    dest = store.path(batch)
    if name not in {p.name for p in folder.glob("*.csv") if not p.is_symlink()}:
        raise ValueError("备份文件名无效")
    data = (folder / name).read_bytes()
    store.replace(batch, digest(dest.read_bytes()), data)
    assert dest.read_bytes() == data
    print("restored", batch, digest(data))


if __name__ == "__main__":
    restore(Store(), *sys.argv[1:])

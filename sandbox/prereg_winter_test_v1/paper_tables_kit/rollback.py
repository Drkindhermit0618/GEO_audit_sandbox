"""Restore the pre-kit code state; default is a temporary-copy rehearsal."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parent
ADDED = {
    'export_paper_tables.py': 'ecb0d254655136831f89d6172906c127f1492999f881be3e63a834b4dbdd46f2',
    'test_paper_tables.py': 'b0126c319024467f7e91e4c3d875988f558578d0d4be1c067d038169f99eb903',
}


def restore(folder):
    for name, expected in ADDED.items():
        p = folder/name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise ValueError('Changed: ' + name)
    for name in ADDED:
        (folder/name).unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    if parser.parse_args().apply:
        restore(ROOT)
    else:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            folder = Path(tmp)
            original = ROOT.parent/'PREREGISTRATION_PROTOCOL.md'
            copy = folder/original.name
            shutil.copyfile(original, copy)
            for name in ADDED:
                shutil.copyfile(ROOT/name, folder/name)
            restore(folder)
            before, after = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (original, copy)]
            assert list(folder.iterdir()) == [copy] and before == after
            print('original', before, 'restored', after, 'byte-identical; added code absent 2/2')

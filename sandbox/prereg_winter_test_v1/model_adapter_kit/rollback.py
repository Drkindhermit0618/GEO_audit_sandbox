"""Remove only the two fingerprinted programs. Default: rehearse on copies."""
import sys
events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

KIT = Path(__file__).resolve().parent
PROTOCOL = 'PREREGISTRATION_PROTOCOL.md'
ORIGINAL = '4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8'
FILES = {
    'openai_adapter.py': '8c27abf292bd46ab62a3eaa5d9e0cc61e27c994c545b8926577748d125c0da44',
    'test_model_adapter.py': '326eaa6647b9e6377adc3c80ab85cb208200894193a0120d9453a8d5fc0c8463',
}


def sha(path):
    if path.is_symlink() or not path.is_file():
        raise SystemExit('not a regular file')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder):
    if folder.is_symlink() or folder.resolve() != folder or sha(folder.parent/PROTOCOL) != ORIGINAL:
        raise SystemExit('path/protocol mismatch')
    if any(sha(folder/name) != expected for name, expected in FILES.items()):
        raise SystemExit('program mismatch')


def remove(folder):
    check(folder)
    for name in FILES:
        (folder/name).unlink()
    after = sha(folder.parent/PROTOCOL)
    if after != ORIGINAL or any((folder/name).exists() for name in FILES):
        raise SystemExit('verification failed')
    print('protocol original', ORIGINAL, 'restored', after, 'byte-identical=True removed=2')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--apply', action='store_true')
    args = p.parse_args()
    git = lambda *a: subprocess.check_output(['git', *a], cwd=KIT, text=True).strip()
    if git('branch','--show-current') != 'exp/winter100-dev':
        raise SystemExit('branch mismatch')
    if Path(git('rev-parse','--show-toplevel')).resolve()/'sandbox/prereg_winter_test_v1/model_adapter_kit' != KIT:
        raise SystemExit('location mismatch')
    check(KIT)
    if args.apply:
        remove(KIT)
    else:
        with tempfile.TemporaryDirectory(dir=KIT) as tmp:
            dst = Path(tmp)/KIT.name
            dst.mkdir()
            shutil.copyfile(KIT.parent/PROTOCOL, dst.parent/PROTOCOL)
            kept = {}
            for f in KIT.iterdir():
                if f.is_file():
                    shutil.copyfile(f, dst/f.name)
                    if f.name not in FILES:
                        kept[f.name] = sha(f)
            remove(dst)
            if {f.name:sha(f) for f in dst.iterdir()} != kept:
                raise SystemExit('retained files changed')
            print('retained:', sorted(kept))
        check(KIT)
        if Path(tmp).exists():
            raise SystemExit('temporary directory remains')
        print('rehearsal only; temporary directory removed; socket.events:', len(events))


if __name__ == '__main__':
    main()

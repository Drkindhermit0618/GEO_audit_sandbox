"""默认在副本演练；--apply 只移除两份指纹匹配的新增脚本。"""
import sys

events = []


def offline(event, args):
    if event.startswith('socket.'):
        events.append(event)
        raise AssertionError(event)


sys.addaudithook(offline)
import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = 'PREREGISTRATION_PROTOCOL.md'
ORIGINAL = '4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8'
TOOLS = {
    'qa_check.py': '172c62a3bb245d7bdce1cb1221708c2481e10be35f69ae213941edeb94149633',
    'test_authoring_qa.py': '06cbf799072bc6b2daf799bd0597f5ad467fc410ab03099680f1f9527ef7d223',
}


def verify(path, expected):
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f'缺失或链接：{path}')
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f'指纹不符：{path}')
    print(path.name, actual)


def preflight(folder):
    verify(folder.parent / PROTOCOL, ORIGINAL)
    for name, digest in TOOLS.items():
        verify(folder / name, digest)


def remove(folder):
    preflight(folder)
    for name in TOOLS:
        (folder / name).unlink()
    verify(folder.parent / PROTOCOL, ORIGINAL)
    if any((folder / name).exists() for name in TOOLS):
        raise SystemExit('回退不完整')
    print('removed=2 protocol byte-identical=True')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    if parser.parse_args().apply:
        remove(HERE)
    else:
        preflight(HERE)
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            copy = Path(tmp) / HERE.name
            copy.mkdir()
            shutil.copyfile(HERE.parent / PROTOCOL, copy.parent / PROTOCOL)
            for name in TOOLS:
                shutil.copyfile(HERE / name, copy / name)
            remove(copy)
        preflight(HERE)
        print('simulation cleanup=', not Path(tmp).exists())
    print('socket.events:', len(events))
    if events:
        raise SystemExit(1)


if __name__ == '__main__':
    main()

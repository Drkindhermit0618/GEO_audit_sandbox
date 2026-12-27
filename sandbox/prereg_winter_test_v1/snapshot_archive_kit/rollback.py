"""默认仅演练；--apply 才移除两个已核验的脚本。"""
import sys
events = []


def guard(name, args):
    if name.startswith('socket.'):
        events.append(name)
        raise AssertionError(name)


sys.addaudithook(guard)
import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
PROTOCOL = KIT.parent / 'PREREGISTRATION_PROTOCOL.md'
EXPECTED = {
    'snapshot_tool.py': '7f081215d7e5c7fad76b12d873ec69bb154d8d4784432fffa428e50ccfb90caa',
    'test_snapshot_archive.py': '641458f9ec0fcb02debe42fdd6419c35ed983e106862251bda9c0f96e69d149e',
}
ORIGINAL = '4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8'


def check(path, expected):
    if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f'拒绝回退：{path}')
    print(path.name, expected)


def remove(folder, protocol):
    check(protocol, ORIGINAL)
    for name, digest in EXPECTED.items():
        check(folder / name, digest)
    for name in EXPECTED:
        (folder / name).unlink()
    check(protocol, ORIGINAL)
    if any((folder / name).exists() for name in EXPECTED):
        raise SystemExit('未清理')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=KIT, text=True).strip()
    if branch != 'exp/winter100-dev' or KIT.parts[-3:] != ('sandbox', 'prereg_winter_test_v1', 'snapshot_archive_kit'):
        raise SystemExit('分支或目录不符')
    check(PROTOCOL, ORIGINAL)
    if args.apply:
        remove(KIT, PROTOCOL)
    else:
        with tempfile.TemporaryDirectory(dir=KIT) as tmp:
            root = Path(tmp)
            copy = root / PROTOCOL.name
            shutil.copyfile(PROTOCOL, copy)
            for name, digest in EXPECTED.items():
                check(KIT / name, digest)
                shutil.copyfile(KIT / name, root / name)
            remove(root, copy)
            if list(root.iterdir()) != [copy] or copy.read_bytes() != PROTOCOL.read_bytes():
                raise SystemExit('副本回退不一致')
            print('byte-identical rollback PASS; removed 2 copies')
    check(PROTOCOL, ORIGINAL)
    print('socket.events:', len(events))


if __name__ == '__main__':
    main()

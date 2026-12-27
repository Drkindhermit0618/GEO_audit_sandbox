"""默认只演练；--apply 校验分支及全部指纹后仅删除两个指定脚本。"""
import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = "PREREGISTRATION_PROTOCOL.md"
SHA = "4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8"
TARGETS = {
    "collab_tool.py": "efe6a4b64bd923346df1b86ff75c21751b5e763abc0257403f69b7b860239549",
    "test_winter_collab.py": "bfef219ca7f9dea0e658d892c1bebb64bdc0c9a2dc7e66fb57248c6c3f58bb26",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder):
    for path, expected in [(folder.parent / PROTOCOL, SHA)] + [
            (folder / name, value) for name, value in TARGETS.items()]:
        if path.is_symlink() or not path.is_file() or digest(path) != expected:
            raise SystemExit("文件缺失或指纹不符，拒绝回退：" + str(path))


def remove(folder):
    check(folder)
    for name in TARGETS:
        (folder / name).unlink()
    if any((folder / name).exists() for name in TARGETS) or digest(folder.parent / PROTOCOL) != SHA:
        raise SystemExit("回退后校验失败")


def main():
    events = []

    def offline(event, args):
        if event.startswith("socket."):
            events.append(event)
            raise AssertionError(event)

    sys.addaudithook(offline)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=HERE).strip()
    if branch != b"exp/winter100-dev":
        parser.error("分支不符")
    check(HERE)
    if args.apply:
        remove(HERE)
        print("已移除指定两项，协议 SHA-256", digest(HERE.parent / PROTOCOL))
    else:
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            folder = Path(tmp) / HERE.name
            folder.mkdir()
            copy = Path(tmp) / PROTOCOL
            shutil.copyfile(HERE.parent / PROTOCOL, copy)
            for name in TARGETS:
                shutil.copyfile(HERE / name, folder / name)
            before = digest(copy)
            remove(folder)
            check(HERE)
            if list(folder.iterdir()) or copy.read_bytes() != (HERE.parent / PROTOCOL).read_bytes():
                raise SystemExit("演练未通过")
            print("演练移除 2/2；协议原件、回退前副本、回退后副本字节一致：",
                  digest(HERE.parent / PROTOCOL), before, digest(copy))
    print("socket.events:", len(events))
    if events:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

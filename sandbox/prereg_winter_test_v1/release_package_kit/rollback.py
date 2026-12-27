"""Rehearse on copies; --apply removes only four verified kit files."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

KIT = Path(__file__).absolute().parent
BASE = KIT.parent
PROTOCOL = "PREREGISTRATION_PROTOCOL.md"
PIN = "4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8"
EXPECTED = {
    "release_audit.py": "8052c57e58c3a21986bc930080e5d65bd9b2daff82b7fac5e8a33731aa0ec87f",
    "README_RELEASE_TEMPLATE.md": "8d153975869468b3743fe5952f657f24e555376c137d45107300b7d61a5e98b8",
    "test_release_package.py": "12a8ac36ffd413b4850429ebd045c9250bf1d53df04a5c26930437861f547a03",
}
SELF = "fa312a690314ccbecda08324977a302d29e04c21d2c5f711c1af0f72589aaaec"


def require(condition):
    if not condition:
        raise SystemExit("Guard mismatch; refusing rollback")


def digest(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024)
    return sha256(path.read_bytes()).hexdigest()


def check(folder, targets):
    require(folder.resolve() == folder and folder.name == "release_package_kit")
    require(digest(folder.parent / PROTOCOL) == PIN)
    for name, expected in targets.items():
        require(digest(folder / name) == expected)


def remove(folder, targets):
    check(folder, targets)
    before = (folder.parent / PROTOCOL).read_bytes()
    for name in targets:
        (folder / name).unlink()
    after = (folder.parent / PROTOCOL).read_bytes()
    require(before == after and all(not (folder / name).exists() for name in targets))
    print("removed", len(targets), "protocol before", sha256(before).hexdigest(),
          "after", sha256(after).hexdigest(), "byte-identical=True")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    require(BASE.name == "prereg_winter_test_v1" and BASE.parent.name == "sandbox")
    require(Path.cwd() in (BASE, KIT))
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=BASE, text=True).strip()
    require(git("branch", "--show-current") == "exp/winter100-dev")
    require(Path(git("rev-parse", "--show-toplevel")).resolve() == BASE.parent.parent)
    script = KIT / "rollback.py"
    actual = digest(script)
    body = script.read_bytes()
    require(body.count(SELF.encode()) == 1)
    require(sha256(body.replace(SELF.encode(), b"0"*64)).hexdigest() == SELF)
    targets = dict(EXPECTED, **{"rollback.py": actual})
    check(KIT, targets)
    print("verified", KIT, targets)
    if args.apply:
        remove(KIT, targets)
    else:
        with tempfile.TemporaryDirectory(dir=KIT) as tmp:
            folder = Path(tmp) / KIT.name
            folder.mkdir()
            shutil.copyfile(BASE / PROTOCOL, folder.parent / PROTOCOL)
            for name in targets:
                shutil.copyfile(KIT / name, folder / name)
            remove(folder, targets)
        check(KIT, targets)
        print("dry-run: originals verified; scratch removed", not Path(tmp).exists())


if __name__ == "__main__":
    main()

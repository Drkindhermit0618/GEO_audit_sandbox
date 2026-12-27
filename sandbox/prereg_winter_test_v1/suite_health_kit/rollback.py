"""默认只删除临时副本；--apply 仅删除校验通过的三个脚本。"""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

KIT = Path(__file__).absolute().parent
ROOT = KIT.parent
DOC = "PREREGISTRATION_PROTOCOL.md"
PIN = "4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8"
EXPECTED = {
    "run_full_suite_check.py": "f6edd0867791a80cc0ee9b9e3db11595489530d60ced858ae6ae57ebe52bb8e7",
    "test_suite_health.py": "fc12e961ba6ef6eaff57af6e507d6daa3e17cdbfde046dd828a76c61df64ae88",
}
SELF = "db0ca6cc1eac3e5277d0a777f03330b23385883c91f032b3277f975d9bf30e0d"


def require(ok):
    if not ok:
        raise SystemExit("校验不符，拒绝回退")


def read(path):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and not getattr(s, "st_file_attributes", 0) & 1024)
    return path.read_bytes()


def verify(folder):
    require(folder.resolve() == folder and folder.name == "suite_health_kit")
    doc = read(folder.parent / DOC)
    require(sha256(doc).hexdigest() == PIN)
    for name, pin in EXPECTED.items():
        require(sha256(read(folder / name)).hexdigest() == pin)
    body = read(folder / "rollback.py")
    require(body.count(SELF.encode()) == 1)
    require(sha256(body.replace(SELF.encode(), b"0" * 64)).hexdigest() == SELF)
    return doc


def remove(folder, original):
    require(verify(folder) == original)
    targets = [folder / n for n in (*EXPECTED, "rollback.py")]
    for path in targets:
        path.unlink()
    after = read(folder.parent / DOC)
    require(after == original and not any(p.exists() for p in targets))
    print("removed=3 protocol before", sha256(original).hexdigest(),
          "after", sha256(after).hexdigest(), "byte-identical=True")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    require(Path.cwd() in (ROOT, KIT) and Path(__file__).name == "rollback.py")
    git = lambda *args: subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    repo = Path(git("rev-parse", "--show-toplevel")).resolve()
    require(ROOT == repo / "sandbox" / "prereg_winter_test_v1")
    require(git("branch", "--show-current") == "exp/winter100-dev")
    original = verify(KIT)
    if args.apply:
        remove(KIT, original)
    else:
        with tempfile.TemporaryDirectory(dir=KIT) as tmp:
            copy = Path(tmp) / KIT.name
            copy.mkdir()
            shutil.copyfile(ROOT / DOC, copy.parent / DOC)
            for name in (*EXPECTED, "rollback.py"):
                shutil.copyfile(KIT / name, copy / name)
            remove(copy, original)
        require(not Path(tmp).exists() and verify(KIT) == original)
        print("演练通过，原件不变，无临时目录")


if __name__ == "__main__":
    main()

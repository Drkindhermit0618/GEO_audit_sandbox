"""受控 Python 脚本启动器；嵌套解释器同样使用此入口。"""
import sys
sys.dont_write_bytecode = True
hits = []


def guard(event, args):
    if event.startswith("socket."):
        hits.append(event)
        with open(marker, "a", encoding="ascii") as out:
            out.write(event + "\n")
        raise PermissionError(event)


sys.addaudithook(guard)
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

boot = str(Path(__file__).absolute())
work = Path(sys.argv[1]).resolve()
marker = work / ".socket"
tempfile.tempdir = str(work)
original = tempfile.TemporaryDirectory
launch = subprocess.run


def boundary(event, args):
    if event == "open":
        if not args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            return
    elif event not in ("os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.chmod",
                       "os.symlink", "os.link", "os.truncate", "shutil.copyfile"):
        return
    paths = args[1:2] if event in ("os.link", "os.symlink", "shutil.copyfile") else (
        args[:2] if event == "os.rename" else args[:1])
    for raw in paths:
        if isinstance(raw, int) or raw == os.devnull:
            continue
        p = Path(os.fsdecode(raw)).absolute()
        if not p.parent.resolve().is_relative_to(work) or (
                event == "open" and not p.resolve().is_relative_to(work)):
            raise PermissionError(f"越界写入 {p}")


sys.addaudithook(boundary)


class LocalTemp(original):
    def __init__(self, suffix=None, prefix=None, dir=None, *args, **kwargs):
        if dir is None or not Path(dir).resolve().is_relative_to(work):
            dir = work
        super().__init__(suffix, prefix, dir, *args, **kwargs)


def nested(cmd, **kwargs):
    if cmd[0] != sys.executable or kwargs.get("shell"):
        raise PermissionError("只允许运行本地 Python")
    i = 1
    while cmd[i] in ("-B", "-S", "-X"):
        i += 2 if cmd[i] == "-X" else 1
    env = dict(kwargs.pop("env", os.environ), TEMP=str(work), TMP=str(work), TMPDIR=str(work))
    return launch([*cmd[:i], "-S", boot, str(work), *cmd[i:]], env=env, **kwargs)


tempfile.TemporaryDirectory = LocalTemp
subprocess.run = nested
sys.argv = sys.argv[2:]
if Path(sys.argv[2] if sys.argv[0]=="-c" else sys.argv[0]).name in (
        "test_citations_kit.py", "test_winter_collab.py", "collab_tool.py", "citations_to_frame.py"):
    import xlsx_io
    xlsx_io.install()
if sys.argv[0] == "-c":
    # 既有 rehearsal 的 -c 引导器自行设置脚本路径。
    code = sys.argv.pop(1)
    exec(code, {"__name__": "__main__"})
else:
    sys.path[0] = str(Path(sys.argv[0]).absolute().parent)
    runpy.run_path(sys.argv[0], run_name="__main__")

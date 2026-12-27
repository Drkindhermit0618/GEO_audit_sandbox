import sys

events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import tempfile

MAN = "rebuttal_manifest.json"
KINDS = {
    "init": {"ledger.json", "summary.md"},
    "audit": {"audit.json", "audit.md"},
    "export": {"response_letter.md", "response_letter.tex",
               "revision_matrix.csv", "revision_matrix.md"},
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe(value):
    raw = str(value)
    win = PureWindowsPath(raw)
    require(raw.strip() and not raw.startswith(("//", "\\\\"))
            and ".." not in win.parts and not win.is_reserved()
            and ":" not in raw[len(win.drive):]
            and not (win.drive and not win.root), "拒绝路径：" + raw)
    path = Path(value).absolute()
    for node in (*reversed(path.parents), path):
        require(not node.name.endswith((" ", ".")) and not node.is_symlink(),
                "拒绝链接或歧义路径：" + str(node))
        try:
            info = node.lstat()
        except FileNotFoundError:
            continue
        require(not getattr(info, "st_file_attributes", 0) & 1024,
                "拒绝重解析点：" + str(node))
    return path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    require(safe(path).is_file(), "文件不存在：" + str(path))
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def inspect(folder, kind=None, strict=True):
    folder = safe(folder)
    manifest = safe(folder / MAN)
    obj = json.loads(manifest.read_text("utf8"))
    require(isinstance(obj, dict) and set(obj) == {"format", "kind", "files"}
            and obj["format"] == "geo-rebuttal-v1" and obj["kind"] in KINDS
            and (not kind or kind == obj["kind"])
            and isinstance(obj["files"], dict)
            and set(obj["files"]) == KINDS[obj["kind"]]
            and all(re.fullmatch("[a-f0-9]{64}", h) for h in obj["files"].values())
            and manifest.read_bytes() == encode(obj).encode(), "非规范清单")
    if strict:
        require({x.name for x in folder.iterdir()} == set(obj["files"]) | {MAN},
                "目录含额外文件或缺件")
    clean = []
    for name, h in obj["files"].items():
        path = safe(folder / name)
        if path.is_file() and digest(path) == h:
            clean.append(path)
        elif strict:
            raise ValueError("产物变动：" + name)
    return clean + [manifest]


def replace(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, safe(path))
    finally:
        Path(tmp).unlink(missing_ok=True)


def publish(folder, kind, texts, force):
    folder = safe(folder)
    require(set(texts) == KINDS[kind], "产物集合错误")
    folder.mkdir(parents=True, exist_ok=True)
    old = {}
    if any(folder.iterdir()):
        require(force, "目标非空")
        old = {p.name: p.read_bytes() for p in inspect(folder, kind)}
    data = {n: v.encode("utf8") for n, v in texts.items()}
    data[MAN] = encode(dict(format="geo-rebuttal-v1", kind=kind,
                            files={n: sha(b) for n, b in data.items()})).encode()
    changed = []
    try:
        for name, content in data.items():
            replace(folder / name, content)
            changed.append(name)
        inspect(folder, kind)
    except BaseException:
        for name in reversed(changed):
            if name in old:
                replace(folder / name, old[name])
            else:
                (folder / name).unlink()
        raise

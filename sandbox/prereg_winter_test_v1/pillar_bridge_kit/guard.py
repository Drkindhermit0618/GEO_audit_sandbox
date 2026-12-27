"""Local, single-writer filesystem boundary and CPython network tripwire."""
import hashlib
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).absolute().parent
PARENT = ROOT.parent
events = []
_probe = None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(path, base=ROOT, leaf=False):
    p = Path(os.fsdecode(path))
    if '..' in p.parts:
        raise ValueError('traversal')
    if str(p).startswith(('//',chr(92)*2)) or (p.drive and not p.root):
        raise ValueError('ambiguous path')
    p = p.absolute()
    p.relative_to(base)
    for node in ([p] if leaf else [*reversed(p.parents), p]):
        if node == Path(p.anchor):
            continue
        if node.name.lower() in ('test', 'held_out') or (os.name == 'nt' and (
                node.is_reserved() or ':' in node.name or node.name.endswith((' ', '.')))):
            raise ValueError('excluded path')
        try:
            info = node.lstat()
        except FileNotFoundError:
            continue
        if node.is_symlink() or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('link/reparse point')
        if not stat.S_ISDIR(info.st_mode) and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError('not a private regular file')
    return p


def audit(event, args, counter=events):
    if event.startswith('socket.') or event in ('urllib.Request','http.client.connect','http.client.send'):
        counter.append(event)
        raise PermissionError(event)
    if event in ('os.link','os.symlink'):
        if not _probe or tuple(map(Path, args[:2])) != _probe:
            raise PermissionError(event)
        if event == 'os.link':
            check(args[0])
        check(args[1])
    elif event == 'open':
        path, _, flags = args
        if not isinstance(path, int) and flags & (os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_RDWR | os.O_TRUNC):
            check(path)
        elif not isinstance(path,int) and any(x.lower() in ('held_out','test') for x in Path(os.fsdecode(path)).parts):
            raise PermissionError('sealed')
    elif event in ('os.remove','os.rename','os.mkdir','os.rmdir','os.truncate','os.utime','os.chmod'):
        if event == 'os.remove' and _probe and Path(args[0]) == _probe[1]:
            return
        for path in args[:2 if event == 'os.rename' else 1]:
            check(path)
    elif event in ('os.system','subprocess.Popen','os.exec','os.spawn','os.posix_spawn','os.startfile','os.fork','os.forkpty'):
        raise PermissionError(event)


sys.addaudithook(audit)
check(ROOT)


def snapshot():
    base = PARENT.parent

    def group(paths):
        result = {}

        def visit(path):
            if path == ROOT:
                return
            check(path, base, leaf=True)
            if path.is_dir():
                for child in sorted(path.iterdir()):
                    visit(child)
            else:
                result[path.relative_to(base).as_posix()] = sha(path.read_bytes())

        for path in paths:
            visit(check(path, base))
        return result

    names = ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')
    return [group([*(base/n for n in names), PARENT/'PREREGISTRATION_PROTOCOL.md']), group([PARENT])]

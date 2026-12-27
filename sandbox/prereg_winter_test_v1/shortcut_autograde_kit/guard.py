"""Fail closed on linked paths and writes outside the kit."""
import hashlib
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).absolute().parent
PARENT = ROOT.parent
events = []


def check(path, base=ROOT, *, walked=False):
    path = Path(path)
    if '..' in path.parts:
        raise ValueError('traversal')
    p = path.absolute()
    p.relative_to(base)
    for item in ([p] if walked else [*reversed(p.parents), p]):
        if item == Path(p.anchor):
            continue
        if os.name == 'nt' and (':' in item.name or item.is_reserved()
                                or item.name.endswith((' ', '.'))):
            raise ValueError('unsafe Windows name')
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if item.is_symlink() or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('linked path')
        if not stat.S_ISDIR(info.st_mode) and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError('not a single regular file')
    return p


_fixture = None


def audit(event, args, counter=events):
    if event.startswith('socket.') or event in {'urllib.Request','http.client.connect','http.client.send'}:
        counter.append(event)
        raise PermissionError(event)
    if _fixture and event in ('os.link','os.symlink','os.remove'):
        src, dst = _fixture
        if event=='os.remove' and Path(args[0])==dst:
            return
        if event!='os.remove' and tuple(map(Path,args[:2]))==(src,dst):
            return
    if event == 'open':
        path, mode, flags = args
        if not isinstance(path, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            check(path)
    elif event in {'os.mkdir','os.remove','os.rmdir','os.chmod','os.rename','os.utime','os.truncate'}:
        for path in args[:2 if event == 'os.rename' else 1]:
            check(path)
    elif event in {'os.link','os.symlink','subprocess.Popen','os.system'}:
        raise PermissionError(event)


sys.addaudithook(audit)
check(ROOT)
sha = lambda b: hashlib.sha256(b).hexdigest()


def snapshot():
    base = PARENT.parent
    check(base, base.parent)
    protected, parent = {}, {}

    def visit(p, table):
        if p == ROOT:
            return
        check(p, base, walked=True)
        if p.is_dir():
            for child in sorted(p.iterdir()):
                visit(child, table)
        else:
            table[p.relative_to(base).as_posix()] = sha(p.read_bytes())

    for name in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2'):
        check(base/name, base.parent)
        visit(base/name, protected)
    visit(PARENT/'PREREGISTRATION_PROTOCOL.md', protected)
    visit(PARENT, parent)
    return [protected, parent]

def probe_link(folder, symbolic):
    """Create and remove a test-only link to an empty, private CSV."""
    global _fixture
    folder = check(folder)
    src,dst = folder/'probe.csv',folder/'linked.csv'
    with src.open('xb'):
        pass
    created = False
    try:
        _fixture = (src,dst)
        try:
            if symbolic:
                dst.symlink_to(src)
            else:
                dst.hardlink_to(src)
            created = True
        except OSError as exc:
            if symbolic and getattr(exc,'winerror',0)==1314:
                print('WinError 1314: symbolic link unavailable; simulated tests required')
                return
            raise
        try:
            check(dst)
        except ValueError:
            print('real link rejected:', 'symbolic' if symbolic else 'hard')
        else:
            raise AssertionError('link accepted')
    finally:
        try:
            if created:
                dst.unlink()
        finally:
            _fixture = None
            src.unlink()

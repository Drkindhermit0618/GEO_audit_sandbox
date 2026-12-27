# Run with python -B rollback_p1.py [--apply]; default verifies on copies.
import hashlib, tempfile, zipfile, sys, shutil, subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
expected={'runner_skeleton.py': 'cd09aba58de9795a021524971a87524c7896b8501d1c9f020a7fccda95c45791', 'schema.py': 'a7e6e69ad6c25901de48995068bbda842cc9b11929e6afeca43a998cef130ba0', 'stats_export.py': 'f339bf964a399c96bd6ecd69692b584e8afd5dc4a8975b7cff3c24182559d812', 'test_p1.py': '7cdbb8c8f68ed922a468e6ffd0aac5fb067fedc4e1725f02d4e708463d62f624', 'validate_test_set.py': '3c9fbaea05f4611d79d38e5605bb5e779a026c249557d314c1f848e1b22d5461', 'verify_p1.py': '58ef35834919c891980544021e8badfd111bec58e2da2a553c0374507e154d9e', 'winter_cli.py': '01dfbd8df97fd0cbb64743df9ea866d6a001e6679455ef70d572e2b7708632bd'}
def digest(data):
    return hashlib.sha256(data).hexdigest()
archive=root/'p1_before.zip'
assert digest(archive.read_bytes())=='4ad461f26ff8a1807238ed2f82564d1366b704075ad4e651fc39376c39242884'
def restore(folder):
    with zipfile.ZipFile(archive) as z:
        for name,h in expected.items():
            p=folder/name
            if p.is_symlink() or digest(p.read_bytes())!=h:
                raise ValueError(name+' changed; stop')
        for name in expected:
            p=folder/name
            if name in z.namelist():
                data=z.read(name)
                p.write_bytes(data)
                print(name,digest(data),digest(p.read_bytes()),'original/restored')
                assert p.read_bytes()==data
            else:
                p.unlink()
                assert not p.exists()
                print(name,'absent as before')
if sys.argv[1:]==['--apply']:
    if subprocess.check_output(['git','branch','--show-current'],cwd=root).strip()!=b'exp/winter100-dev':
        raise ValueError('wrong branch')
    restore(root)
elif not sys.argv[1:]:
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        for name in expected:
            shutil.copyfile(root/name,Path(tmp)/name)
        restore(Path(tmp))
else:
    raise SystemExit(2)

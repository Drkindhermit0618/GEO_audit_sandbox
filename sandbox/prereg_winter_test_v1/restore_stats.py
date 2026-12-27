"""Restore pre-change copies in an isolated directory; never overwrite the worktree."""
import hashlib
from pathlib import Path
import tempfile
from zipfile import ZipFile

EXPECTED = {
    "PREREGISTRATION_PROTOCOL.md": "1d154c598d5f38a914e3b8b537e0fe15eb319c86b36dd6c7282d0ad300045d39",
    "schema.py": "2a9e2252139751ef00c58f29da0d366a09d45c634a474c87f3215268d9c0a028",
    "validate_test_set.py": "2c9e7125ed3bcca6ba317ad6ad6445d08fd7bd2198d6cb02f11a901296057aa8",
    "runner_skeleton.py": "830c15f173aa2be1858d490d89df0b6968b9026239ff3525e49649c07d044d9a",
    "verification.log": "f72f8cfec3a8b792a0d17e6737ccc029e2bd5345003bf9870c09fc3c22a5488f"
}


def restore(target):
    with ZipFile(Path(__file__).with_name('before_stats.zip')) as z:
        for name, sha in EXPECTED.items():
            f = target/name
            with f.open('xb') as out:
                out.write(z.read(name))
            digest = hashlib.sha256(f.read_bytes()).hexdigest()
            print(name, digest, 'identical:', digest == sha)
            if digest != sha:
                raise ValueError(name)


if __name__ == '__main__':
    import sys
    root = Path(__file__).resolve().parent
    if '--keep' in sys.argv:
        folder = root/'restored_stats'
        folder.mkdir()
        restore(folder)
    else:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            restore(Path(tmp))

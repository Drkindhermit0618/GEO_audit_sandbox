"""Restore pre-upgrade originals in an isolated directory; --apply restores in place."""
from pathlib import Path
import hashlib
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=here) as tmp, zipfile.ZipFile(here/'before100.zip') as z:
    target = here if sys.argv[1:] == ['--apply'] else Path(tmp)
    for name in z.namelist():
        assert Path(name).name == name
        raw = z.read(name)
        dest = target/name
        dest.write_bytes(raw)
        result = dest.read_bytes()
        assert result == raw
        print(name, len(result), hashlib.sha256(result).hexdigest(), 'identical')

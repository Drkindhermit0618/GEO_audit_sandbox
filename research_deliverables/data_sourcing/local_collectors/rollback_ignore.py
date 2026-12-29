"""只撤销此次追加；有别的改动就停止。"""
from pathlib import Path
from hashlib import sha256

p = Path(__file__).resolve().parent.parent/'public_web_snapshots/.gitignore'
original = b'raw_html_local/\n__pycache__/\n'
if p.read_bytes() != original + b'_offline_blocked_backup/\n':
    raise SystemExit('unexpected file; stopped')
p.write_bytes(original)
print(p, sha256(p.read_bytes()).hexdigest())

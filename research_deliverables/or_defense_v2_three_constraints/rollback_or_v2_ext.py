"""Run with -B to withdraw the five unchanged outputs; preserve evidence and solver."""
from pathlib import Path
from hashlib import sha256
import subprocess

root = Path(__file__).resolve().parent
pins = """fc6c88280bcbd6ca3bcffe5416648a0980c645a29747aae8551a5d59753c475f sensitivity_frontier.py
24edd5eb99c63334107c3f4a1f73747259ec91cd7434aead78f99043f75c5a5b robust_check.py
4a04fc5f7adcb2d4b16ecbe62be17d0aff17da5b9df1d511def3f6e90c1a72c9 sensitivity_grid.csv
3d4c194b3cd77121a375a1e5fd8a3f3eb08e9a949ac55a4a1156e8efd10611e6 robust_bounds.csv
cf4c779b3018ef071de2d5091df3d296b61e533cac27db0e1f66dcea20b2e4ae or_sensitivity_and_robustness_memo.md
bb52a91ccb9203ca228d9804626111a87f1d8520971e6d917a2cdc0846f03824 solve_three_constraints_or.py""".splitlines()
if subprocess.check_output(["git","branch","--show-current"],cwd=root).strip()!=b"exp/winter100-dev":
    raise SystemExit("Wrong branch")
paths = []
for line in pins:
    digest, name = line.split()
    p = root/name
    if p.is_symlink() or sha256(p.read_bytes()).hexdigest()!=digest:
        raise SystemExit("Changed: "+name)
    paths.append(p)
for p in paths[:-1]:
    p.unlink()
print("Restored: five additions absent; solver unchanged",sha256(paths[-1].read_bytes()).hexdigest())

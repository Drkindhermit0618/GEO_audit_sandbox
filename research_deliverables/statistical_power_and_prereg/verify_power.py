"""Run from the winter100 dev branch with Python -B -X utf8."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOG = HERE / "verification_power.log"
SCRIPT = HERE / "power_and_mde_analysis.py"
TABLE = HERE / "mde_and_ci_table.csv"
PLAN = HERE / "prereg_statistical_plan.md"
CARD = ROOT / "sandbox/prereg_winter_test_v1/artifact_card_kit/baseline.json"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def log(line):
    with LOG.open("a", encoding="utf-8", newline="") as f:
        f.write(line + "\n")
    print(line)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def readback(path):
    data = path.read_bytes()
    log(f"{path.relative_to(ROOT).as_posix()} bytes={len(data)} sha256={digest(data)} "
        f"first={data.decode('utf-8').splitlines()[0]}")
    return data


def run(*cmd):
    p = subprocess.run(cmd, cwd=HERE, capture_output=True, encoding="utf-8", errors="replace")
    log(json.dumps(dict(cmd=cmd, stdout=p.stdout, stderr=p.stderr, exit=p.returncode)))
    p.check_returncode()
    return p.stdout.strip()


def baseline():
    card = CARD.read_bytes()
    check(digest(card) == "c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1", "card")
    ref = json.loads(card.decode("utf-8-sig"))["protected"]
    paths = [CARD.parents[1] / "PREREGISTRATION_PROTOCOL.md"]
    for name in "materials/dev materials/dev_winter materials/dev_winter_v2 dryrun runs".split():
        base = ROOT / "sandbox" / name
        check(base.resolve() == base, base)
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d.lower() not in {"test","held_out"}
                       and Path(root,d).resolve() == Path(root,d)]
            paths.extend(Path(root,f) for f in files)
    check(all(p.resolve() == p and not p.is_symlink() for p in paths), "link")
    now = {p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in paths}
    delta = [len(now.keys()-ref.keys()), len(ref.keys()-now.keys()),
             sum(now[k]!=ref[k].lower() for k in now.keys() & ref.keys())]
    log(f"620 baseline count={len(now)} added/deleted/changed="
        + json.dumps(delta,separators=(",",":")) + " manifest_sha256=" + digest(card))
    check(len(now)==len(ref)==620 and not any(delta), "baseline")


def validate():
    import power_and_mde_analysis as model
    with TABLE.open(encoding="utf-8",newline="") as f:
        rows = list(csv.DictReader(f))
    check(len(rows)==50, "row count")
    for n in (25,100):
        group = [r for r in rows if int(r["n"])==n]
        check([float(r["p"]) for r in group if r["kind"]=="Wilson"] ==
              [i/100 for i in range(5,51,5)], "p grid")
        check([float(r["q"]) for r in group if r["kind"]=="McNemar"] ==
              [i/100 for i in (*range(5,51,5),60,70,80,90,100)], "q grid")
        for r in group:
            if r["kind"]=="Wilson":
                p,z = float(r["p"]),1.959963984540054
                h = z*math.sqrt(4*n*p*(1-p)+z*z)/(2*(n+z*z))
                check(abs(h-float(r["wilson95_halfwidth"]))<1e-10, r)
                continue
            q = float(r["q"])
            peak = sum(math.comb(n,d)*q**d*(1-q)**(n-d) for d in range(8,n+1))
            check(abs(peak-float(r["max_power"]))<1e-10, r)
            power = model.power_curve(n,q)
            check(power(0)<=1/120+1e-12, "null size")
            if peak < .8:
                check(r["mde_abs"]=="NA" and r["status"]=="unattainable", r)
            else:
                m = float(r["mde_abs"])
                check(0<m<=q and power(m-1e-8)<.8<=power(min(q,m+1e-8)), r)
    log("PASS 20 Wilson widths, 30 exact null sizes, directional maxima and MDE boundaries")


def verify():
    check(subprocess.check_output(["git","branch","--show-current"],cwd=HERE,text=True).strip()=="exp/winter100-dev","branch")
    LOG.write_bytes(b"Winter100 offline power verification\n")
    log("readback first=" + LOG.read_text().splitlines()[0] + " initial_bytes=" + str(LOG.stat().st_size))
    log("worker=Codex provider=offline method=exact enumeration Python="+sys.version.split()[0])
    log("PARENT_PATH=<not supplied> PARENT_SHA256=<not supplied> NEXT_REVISION=<not supplied> CANDIDATE_PATH=<not supplied>")
    log("branch guard + recheck: branch="+run("git","branch","--show-current")+" source="+run("git","rev-parse","HEAD"))
    baseline()
    readback(Path(__file__).resolve())
    readback(SCRIPT)
    readback(PLAN)
    original = readback(TABLE) if TABLE.exists() else None
    outputs = []
    for i in (1,2):
        run(sys.executable,"-B","-X","utf8",SCRIPT.name)
        outputs.append(readback(TABLE))
    check(outputs[0]==outputs[1] and original in (None,outputs[0]), "byte mismatch")
    log("PASS repeated CSV byte equality")
    validate()
    baseline()
    log("PASS offline verification")


if __name__ == "__main__":
    try:
        verify()
    except Exception as exc:
        print("FAIL", repr(exc), file=sys.stderr)
        raise

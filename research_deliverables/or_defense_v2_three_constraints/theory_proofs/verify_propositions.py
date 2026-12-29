"""Offline analytical check. Run with python -B verify_propositions.py."""
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
TOL = 1e-9
FIELDS = "calls rounds clean risk H L error".split()
FAMILIES = ("static", "dynamic")


def static(B, L, c):
    if B < 2 or L < 2:  # grid only
        return None
    a, d = 6-4*c, 1-c
    # z=t-w; upper lines expressed as intercept + slope*w
    lines = [((B-2)/a, -(9-8*c)/a), (.5, -16/6),
             ((L-2)/d, (2*c-1)/d)]
    w = 0.
    if c > .5:
        h, m = lines[-1]
        w = max(0., min((u-h)/(m-v) for u, v in lines[:2]))
    z = min(u+v*w for u, v in lines)
    t = z+w
    return (dict(P=1-t-w, K=0., W=w, T=t),
            (2+a*z+(9-8*c)*w, 2+d*z+(1-2*c)*w,
             .90-.06*z-.16*w, (53-3*w)/96,
             (14-12*t-14*w)/48, (23-5*z)/48), 0.)


def dynamic(B, L, c, e):
    if B < 2 or L < 2:
        return None
    Q = min((B-2)/(8-4*c), (L-2)/(3-c))
    for k, q0, n0, x0, y0 in [(1,.205,.1,.5,.75), (2,.099,.03,.3,.45),
                               (3,.038,.01,.1,.2), (4,0,0,0,0)]:
        if k == 4:
            e = 0.
        if e > (Q-q0)/(1-2*q0)+1e-12:
            continue
        q, n, x, y = [p+e*(1-2*p) for p in (q0,n0,x0,y0)]
        return (f"k={k}", (2+(8-4*c)*q, 2+(3-c)*q, .90-.06*n,
                           (53+4*(x-y))/96, (14-12*x)/48, (23-5*y)/48),
                (x+y)/2-n)
    raise ArithmeticError("missing fallback")


def stress(plan, b, limit, c):
    _, (C,D,A,R,H,M), slope = plan
    mean = (H+M)/2
    rmax = min(1., .2+min((b-C)/(8-4*c), (limit-D)/(3-c))/slope) if slope else 1.
    delta = (R-.54)/mean
    cb, dl = C+.01*slope*(8-4*c), D+.01*slope*(3-c)
    bad = [k for k, fail in (("B",cb>b+TOL), ("L",dl>limit+TOL),
                              ("clean",A<.87-TOL), ("risk",delta<.05-TOL)) if fail]
    return dict(nominal=M, lower=.95*M, upper=1.05*M, drift_pp=5*M,
                B_required=cb, L_required=dl, clean=A, risk_min=R-.05*mean,
                rho_max=rmax, relative_error_limit=delta, violations="+".join(bad) or "none",
                traffic_feasible=int(rmax>=.21-TOL), error_feasible=int(delta>=.05-TOL),
                joint_feasible=int(not bad))


def rows(name):
    with (SRC/name).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def main():
    if not __debug__ or subprocess.check_output(
            ["git","branch","--show-current"], cwd=SRC).strip()!=b"exp/winter100-dev":
        raise RuntimeError("branch or assertions")
    sys.path.insert(0, str(SRC))
    import solve_three_constraints_or as base
    base.baseline()
    ref = static(4,3,0)[1][-1]
    for e, k, sign in [(151/802,2,1),(151/802+1e-7,3,-1),(2/9,3,0),
                       (.225,3,1),(53/231,3,1),(53/231+1e-7,4,-1)]:
        label, metrics, _ = dynamic(4,3,0,e)
        gap = ref-metrics[-1]
        assert label==f"k={k}" and (abs(gap)<TOL if not sign else sign*gap>TOL)
        print("boundary",e,label,"static minus dynamic",gap)
    sources = {n: hashlib.sha256((SRC/n).read_bytes()).hexdigest() for n in
               ("solve_three_constraints_or.py","sensitivity_frontier.py","robust_check.py",
                "sensitivity_grid.csv","robust_bounds.csv")}
    errors, maxima, counts = [], defaultdict(float), Counter()
    predicted, robust = {}, {}
    keys = set(product([i/2 for i in range(3,13)], [j/4 for j in range(4,17)],
                       [i/5 for i in range(5)], [i/20 for i in range(6)]))
    for key in sorted(keys):
        s, d = static(*key[:3]), dynamic(*key)
        assert bool(s)==bool(d)
        gap = (s[1][-1]-d[1][-1])*100 if s else None
        win = ("neither" if not s else "tie" if abs(gap)<=100*TOL
               else "dynamic" if gap>0 else "static")
        predicted[key] = win, gap, s, d
        counts[win] += 1
        if s:
            for fam, plan in zip(FAMILIES,(s,d)):
                robust[key+(fam,)] = plan
    assert len(robust)==4860

    def check(field, val, actual):
        if isinstance(val, dict):
            parts = re.findall(r"([0-9.eE+-]+)([PKWT])", actual)
            if parts and "+".join(a.lstrip("+")+k for a,k in parts)==actual:
                weights = {k:float(a) for a,k in parts}
                for k,v in val.items():
                    check(field+"."+k,v,str(weights.get(k,0)))
                return
        elif isinstance(val,(int,float)) and actual:
            diff = abs(val-float(actual))
            maxima[field] = max(maxima[field],diff)
            if diff<=TOL:
                return
        elif actual==("" if val is None else val):
            return
        errors.append(dict(key=key, field=field, expected=val, observed=actual))

    summary = {}
    for mode, name, target in [("grid","sensitivity_grid.csv",keys),
                               ("stress","robust_bounds.csv",set(robust))]:
        seen, ok = set(), 0
        for row in rows(name):
            key = tuple(float(row[f]) for f in ("B","L","c","epsilon"))
            b,l,c,e = key
            win,gap,s,d = predicted[key]
            start = len(errors)
            if mode=="grid":
                check("winner",win,row["winner"])
                check("static_minus_dynamic_pp",gap,row["static_minus_dynamic_pp"])
                prev = predicted.get((b-.5,l,c,e))
                check("change_from_lower_B",int(bool(prev and prev[0]!=win)),row["change_from_lower_B"])
                for fam,p in zip(FAMILIES,(s,d)):
                    check(fam+"_policy",p[0] if p else None,row[fam+"_policy"])
                    for i,f in enumerate(FIELDS):
                        check(fam+"_"+f,p[1][min(i,5)] if p else None,row[fam+"_"+f])
            else:
                key += (row["family"],)
                p = robust[key]
                for f,v in dict(stress(p,b,l,c),policy=p[0],nominal_winner=win).items():
                    check(f,v,row[f])
            assert key not in seen
            seen.add(key)
            ok += len(errors)==start
        assert seen==target
        summary[mode] = dict(rows=len(seen),matched=ok,rate=ok/len(seen))
    base.baseline()
    assert not base.events
    report = dict(summary=summary, predicted_winners=counts, tolerance=TOL,
                  max_absolute_errors=maxima, mismatches=errors, sha256=sources,
                  excluded="Pareto flags", socket_events=base.events)
    path = HERE/"proposition_verification.json"
    path.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf8")
    assert json.loads(path.read_bytes())==json.loads(json.dumps(report))
    print(summary, counts, "max_abs",max(maxima.values()),"errors",len(errors), errors[:2])
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())

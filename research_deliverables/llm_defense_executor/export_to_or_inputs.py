"""Five-arm measured-input adapter to the four-dimensional v2 vertex kernel."""
import argparse
import json
import math
import sys
from itertools import combinations
from run_llm_benchmark import HERE, LEVELS, run_dir, corpus, BLIND, SOURCE

sys.path.insert(0, str(HERE.parent / "or_defense_v2_three_constraints"))
import solve_three_constraints_or as v2


def convert(report, mode="live"):
    cfg = report["config"]
    if (cfg["mode"], cfg["blind"], cfg["source"]) != (mode, BLIND, SOURCE):
        raise ValueError("unexpected provenance")
    rows = report["rows"]
    if tuple(r["strategy"] for r in rows) != LEVELS:
        raise ValueError("expected L0-L4")
    domains = sorted(rows[0]["domain_errors"])
    if len(domains) != 4:
        raise ValueError("need four domains")
    out = {}
    for r in rows:
        if r["n"] != 400 or sorted(r["domain_errors"]) != domains:
            raise ValueError("full balanced run required")
        rates = [r["clean"], r["risk"], *r["domain_errors"].values()]
        if not all(0 <= x <= 1 for x in rates):
            raise ValueError("invalid rates")
        c, d = r["avg_calls"], r["serial_rounds"]
        if not (1 <= d <= c < math.inf and math.isclose(c*400, r["attempts"], rel_tol=0.0, abs_tol=1e-9)):
            raise ValueError("inconsistent attempts")
        out[r["strategy"]] = [c, d, r["clean"], r["risk"],
                              *[r["domain_errors"][k] for k in domains]]
    return dict(config=cfg, columns=["calls","rounds","clean","risk",*domains], data=out)


def solve(params, B=4, L=3, ac=.87, ar=.54):
    """Static randomized policy: minimize max domain error, then mean calls."""
    rows = [params["data"][k] for k in LEVELS]
    calls, depth, clean, risk, *errors = zip(*rows, strict=True)
    bounds = [(calls,B,1), (depth,L,1), (clean,ac,-1), (risk,ar,-1)]
    walls = [(v,b) for v,b,_ in bounds]
    walls += [([int(i == j) for i in range(5)], 0) for j in range(5)]
    best = None
    # At least one domain binds the minimax objective. Eliminate its epigraph
    # variable, then substitute p4=1-sum(p0..p3) for the v2 intersection().
    for i, active in enumerate(errors):
        ties = [([a-b for a,b in zip(active, other)], 0) for other in errors[i+1:]]
        for vertex in combinations(walls+ties, 4):
            x = v2.intersection([([a-v[-1] for a in v[:-1]], b-v[-1]) for v,b in vertex])
            if x is None:
                continue
            p = (*x, 1-sum(x))
            if min(p) < -v2.EPS:
                continue
            if any(s*(v2.dot(p,v)-b) > v2.EPS for v,b,s in bounds):
                continue
            err = max(v2.dot(p,e) for e in errors)
            candidate = (round(err,11), round(v2.dot(p,calls),11), p)
            if best is None or candidate < best:
                best = candidate
    if best is None:
        return {"feasible": False}
    e,c,p = best
    return dict(feasible=True, worst_domain_error=e, calls=c, rounds=v2.dot(p,depth),
                clean=v2.dot(p,clean), risk=v2.dot(p,risk), weights=dict(zip(LEVELS,p)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="winter")
    for k, v in dict(B=4,L=3,ac=.87,ar=.54).items():
        parser.add_argument("--"+k, type=float, default=v)
    args = vars(parser.parse_args())
    folder = run_dir(args.pop("run"))
    if (folder/"writer.lock").exists():
        parser.error("run in progress")
    if not all(math.isfinite(v) for v in args.values()):
        parser.error("nonfinite bound")
    params = convert(json.loads((folder/"summary.json").read_bytes()))
    path = folder/"or_inputs.json"
    path.write_text(json.dumps(params, indent=2), "utf8")
    print(json.dumps(solve(json.loads(path.read_bytes()), **args), indent=2))

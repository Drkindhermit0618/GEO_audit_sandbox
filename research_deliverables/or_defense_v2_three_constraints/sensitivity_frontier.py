"""Offline dev grid; python -B sensitivity_frontier.py (Python 3.11+)."""
import sys
sys.dont_write_bytecode = True
import csv
import subprocess
from itertools import combinations, product
from functools import lru_cache
from typing import NamedTuple

import solve_three_constraints_or as base

EPS = base.EPS
HERE = base.HERE
CLEAN = (.90, .85, .80, .84)
AXES = (range(3, 13), range(4, 17), range(5), range(6))


def inputs():
    if not __debug__:
        raise RuntimeError("Assertions required")
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=HERE)
    assert branch.strip() == b"exp/winter100-dev"
    base.baseline()
    return base.read()


class Plan(NamedTuple):
    policy: str
    calls: float
    rounds: float
    clean: float
    risk: float
    H: float
    L: float
    dc_drho: float = 0.
    dd_drho: float = 0.

    @property
    def error(self):
        return max(self.H, self.L)

    @property
    def point(self):
        return tuple(round(x, 11) for x in (self.calls, self.rounds, self.error))

    def feasible(self, b, limit):
        return (self.calls <= b+EPS and self.rounds <= limit+EPS and
                self.clean >= .87-EPS and self.risk >= .54-EPS)


def best(pool, b, limit):
    return min((p for p in pool if p.feasible(b, limit)),
               key=lambda p: (p.point[2], p.point[0], p.point[1]), default=None)


def static(data, b, limit, c):
    # L dominates H componentwise, so minimax is linear on the simplex.
    rows = []
    for i, name in enumerate(base.KEYS):
        a, u, h, l = data[name]
        assert l >= h
        hit = c if name in "WT" else 0
        rows.append((base.old.plan[name]-4*hit, (2,2,2,3)[i]-hit,
                     CLEAN[i], (a+u)/2, h, l))
    cols = list(zip(*rows))
    walls = [(tuple(float(i == j) for i in range(4)), 0.) for j in range(4)]
    walls.extend(zip(cols[:4], (b, limit, .87, .54)))
    for active in combinations(walls, 3):
        x = base.intersection([((1,1,1,1), 1.), *active])
        if x is not None and min(x) >= -EPS:
            assert abs(sum(x)-1) < EPS
            label = "+".join(f"{v:.12g}{k}" for k,v in zip(base.KEYS,x) if v > EPS)
            yield Plan(label, *(base.dot(x, col) for col in cols))


def dynamic(data, c, eps):
    # Flip the threshold decision independently, except for disabled routing.
    a, u, h, l = data["P"]
    t, v, w, z = data["T"]
    for k, tail in base.TAIL.items():
        n, x, y = (eps+(1-2*eps)*p if k != 4 else 0. for p in tail)
        slope = (x+y)/2-n
        q = n+.2*slope
        cost, depth = 8-4*c, 3-c
        yield Plan(f"k={k}", 2+q*cost, 2+q*depth, .90-.06*n,
                   (a+x*(t-a)+u+y*(v-u))/2, h+x*(w-h), l+y*(z-l),
                   slope*cost, slope*depth)


def grid(data):
    @lru_cache(None)
    def mix(b, limit, c):
        return best(static(data,b,limit,c), b,limit)

    for i,j,k,m in product(*AXES):
        b, limit, c, e = i/2, j/4, k/5, m/20
        yield (b,limit,c,e), (mix(b,limit,c), best(dynamic(data,c,e),b,limit))


def winner(s, d):
    if not s or not d:
        return "static_only" if s else "dynamic_only" if d else "neither"
    gap = s.error-d.error
    return "tie" if abs(gap) <= EPS else "dynamic" if gap > 0 else "static"


def frontier(points):
    return {p for p in points if not any(
        q != p and all(a <= b for a,b in zip(q,p)) for q in points)}


def write(name, rows):
    path = HERE/name
    with path.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    with path.open(encoding="utf8", newline="") as f:
        assert sum(1 for _ in csv.DictReader(f)) == len(rows)
    print(name, len(rows))
    base.baseline()
    assert not base.events


def main():
    data = inputs()
    for cache in (False, True):
        ref = base.solve(data,cache)[1:]
        for pool, r in zip((static(data,4,3,int(cache)),dynamic(data,int(cache),0)),ref):
            assert all(abs(a-b)<EPS for a,b in zip(best(pool,4,3)[1:7],r[1]))
    cells = dict(grid(data))
    assert len(cells) == 3900
    sets = {}
    for (_,_,c,e), pair in cells.items():
        for family,p in zip(("static","dynamic"),pair):
            if p:
                sets.setdefault((c,e,family),set()).add(p.point)
                sets.setdefault((c,e,"both"),set()).add(p.point)
    fronts = {k:frontier(v) for k,v in sets.items()}
    rows = []
    for (b,limit,c,e), (s,d) in cells.items():
        outcome = winner(s,d)
        prev = cells.get((b-.5,limit,c,e))
        row = dict(B=b,L=limit,c=c,epsilon=e,winner=outcome,
                   change_from_lower_B=int(prev is not None and winner(*prev)!=outcome),
                   static_minus_dynamic_pp=100*(s.error-d.error) if s and d else None)
        for family,p in zip(("static","dynamic"),(s,d)):
            for field in (*Plan._fields[:7],"error"):
                row[family+"_"+field] = getattr(p,field) if p else None
            for scope in (family,"both"):
                row[family+"_pareto_"+scope] = int(bool(p and p.point in fronts[c,e,scope]))
        rows.append(row)
    write("sensitivity_grid.csv", rows)


if __name__ == "__main__":
    main()

"""路线 B 开发集情景求解；Python 3.11+，不写文件。"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
from itertools import combinations, product
from hashlib import sha256
import json
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REG = ROOT / "sandbox/prereg_winter_test_v1"
sys.path[:0] = [str(HERE.parent / "or_dev_prototype"), str(REG / "suite_health_kit")]
from run_full_suite_check import protected, events
import solve_dev_or_prototype as old

EPS = 1e-9
KEYS = "PKWT"
# 敏感性假设：触发至少 k 项的条件概率，列为正常、H、L。
TAIL = {1: (.10, .50, .75), 2: (.03, .30, .45),
        3: (.01, .10, .20), 4: (0., 0., 0.)}


def baseline():
    ref = next(x for x in json.loads((REG/"bib_audit_kit/baseline.json").read_bytes())
               if "protocol" in x)
    ref["prereg_winter_test_v1/PREREGISTRATION_PROTOCOL.md"] = ref.pop("protocol")
    now = protected()
    print("620 added/deleted/changed", [len(now.keys()-ref.keys()), len(ref.keys()-now.keys()),
          sum(now[k] != ref[k] for k in now.keys() & ref.keys())])
    assert now == ref and len(now) == 620


def read():
    right, worst = old.inputs()
    for path in [Path(old.__file__), *(ROOT/p for p in old.SOURCES)]:
        print(path.relative_to(ROOT), sha256(path.read_bytes()).hexdigest())
    block = (ROOT/next(iter(old.SOURCES))).read_text(encoding="utf8").split(
        "### clean_dev_v1")[1].split("## 5｜")[0]
    rows = {}
    for line in block.splitlines():
        if line.startswith("|全体|"):
            _, g, name, n, a, e, *_ = line.strip("|").split("|")
            rows[name, g] = int(a)/int(n), int(e)/int(n)
    out = {}
    for i, name in old.names.items():
        ah, eh = rows[name, "H"]
        al, el = rows[name, "L"]
        assert el >= eh and abs(el*48-worst[i]) < EPS and abs(al*48-right[i]) < EPS
        out[i] = ah, al, eh, el
    print("H/L accuracy then adoption", out)
    return out


def dot(x, y):
    return sum(a*b for a, b in zip(x, y, strict=True))


def intersection(eq):
    # 四个独立的活跃等式，列主元消去。
    a = [[*v, b] for v, b in eq]
    for j in range(4):
        k = max(range(j, 4), key=lambda i: abs(a[i][j]))
        if abs(a[k][j]) < 1e-12:
            return None
        a[j], a[k] = a[k], a[j]
        a[j] = [x/a[j][j] for x in a[j]]
        for i in range(4):
            if i != j:
                a[i] = [x-a[i][j]*y for x, y in zip(a[i], a[j])]
    return tuple(row[-1] for row in a)


def solve(data, cache=False, clean=(.90,.85,.80,.84), B=4, L=3,
          ac=.87, ar=.54, cap=None, tail=TAIL):
    # 每行：在线调用、串行轮次、正常正确、高风险正确、H错采、L错采。
    cost = (2,4,1,4) if cache else tuple(old.plan[i] for i in KEYS)
    depth = (2,2,1,2) if cache else (2,2,2,3)
    rows = [(cost[j], depth[j], clean[j], (a+b)/2, h, l)
            for j, (a,b,h,l) in enumerate(data[i] for i in KEYS)]
    cols = list(zip(*rows))
    # L 逐列不低于 H，所以静态 minimax 等价于线性目标 L。
    assert all(r[5] >= r[4] for r in rows)
    bounds = [(1,L,1), (2,ac,-1), (3,ar,-1)]
    bounds += [(0,B,1)] if cap is None else [(4,cap,1),(5,cap,1)]
    units = [tuple(float(i == j) for j in range(4)) for i in range(4)]
    walls = [(v,0) for v in units] + [(cols[j],b) for j,b,_ in bounds]
    pools = [[], [], []]

    def add(idx, label, r):
        if all(s*(r[j]-b) <= EPS for j,b,s in bounds):
            pools[idx].append((label,r))

    for i, r in enumerate(rows):
        add(0, KEYS[i], r)
    for active in combinations(walls, 3):
        p = intersection([((1,1,1,1),1), *active])
        if p is None or min(p) < -EPS:
            continue
        assert abs(sum(p)-1) < EPS
        add(1, "+".join(f"{x:.6g}{i}" for i,x in zip(KEYS,p) if x>EPS),
            tuple(dot(p,v) for v in cols))

    def blend(x,y,q):
        return x+(y-x)*q

    # P 已付费；触发后完整重跑 T，以 T 替换 P。组内信号与两策略结局独立。
    a,b,h,l = data["P"]
    u,v,w,z = data["T"]
    for k,(c,x,y) in tail.items():
        q = dot((.8,.1,.1),(c,x,y))
        add(2, f"k={k} q={q:.3f}", (2+q*cost[3], 2+q*depth[3],
            blend(clean[0],clean[3],c), (blend(a,u,x)+blend(b,v,y))/2,
            blend(h,w,x), blend(l,z,y)))

    def key(item):
        r = item[1]
        pair = round(max(r[4:]),11), round(r[0],11)
        return pair if cap is None else pair[::-1]

    best = [min(pool,key=key,default=None) for pool in pools]
    if best[0]:
        assert best[1] and key(best[1])[0] <= key(best[0])[0]+EPS
    for item in filter(None,best):
        C,D,A,R,H,M = item[1]
        assert D <= L+EPS and A >= ac-EPS and R >= ar-EPS
        assert C <= B+EPS if cap is None else max(H,M) <= cap+EPS
    return best


def show(tag, result):
    print(tag, " | ".join("INFEASIBLE" if not r else r[0]+" "+
          " ".join(f"{x:.6f}" for x in r[1]) for r in result))


def main():
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    assert subprocess.check_output(["git","branch","--show-current"],cwd=ROOT).strip()==b"exp/winter100-dev"
    baseline()
    data = read()
    print("fixed | static | dynamic : calls rounds clean risk H L")
    for cache in (False,True):
        base = solve(data,cache)
        show(f"cache={cache}",base)
        t = .5 if cache else 1/3
        assert abs(base[1][1][5]-(23-5*t)/48)<EPS
        assert abs(base[2][1][5]-19.25/48)<EPS
        rev = solve(data,cache,cap=.42)
        show("min calls @42%",rev)
        assert not rev[0] and not rev[1] and rev[2]
        rev = solve(data,cache,cap=.43)
        show("min calls @43%",rev)
        assert not rev[0] and abs(rev[1][1][0]-(2+.472*(2 if cache else 6)))<EPS
        assert not any(solve(data,cache,ar=.7))
        for p,t in product((.85,.90,.95),(.78,.84,.90)):
            show(f"normal P={p} T={t}",solve(data,cache,(p,.85,.80,t)))
        for arg,grid in dict(B=[2,3,6,8],L=[2,2.3],ac=[.89,.91],ar=[.55,.56,.60]).items():
            for x in grid:
                show(f"{arg}={x}",solve(data,cache,**{arg:x}))
        weak = solve(data,cache,tail={k:(q[0],)*3 for k,q in TAIL.items()})
        show("uninformative",weak)
        assert weak[2][1][5] > weak[1][1][5]
    baseline()
    assert not events
    print("PASS: source hashes, feasibility, analytic optima, infeasible case, zero socket events")


if __name__ == "__main__":
    main()


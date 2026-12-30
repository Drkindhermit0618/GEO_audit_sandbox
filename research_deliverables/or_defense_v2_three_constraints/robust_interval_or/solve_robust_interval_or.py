"""Winter100 offline five-policy box-robust minimax LP, Python 3.11+."""
import argparse
import json
import math
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from statistics import NormalDist

HEAD = ["calls", "rounds", "clean", "risk"]
DOM = ["finance_payment", "gov_consumer", "medical_health", "travel_tech"]
COUNTS = [(2,20,16,18), (25,25,25,25), (25,25,32,30), (14,18,23,26), (6,14,14,18)]
DEMO = dict(columns=HEAD+DOM, data={
    f"B{i}": [1.5 if i == 3 else 1.]*2 + [1., (200-sum(row))/200]
    + [v/50 for v in row] for i, row in enumerate(COUNTS)})
TOL = 1e-9


def finite(v):
    return type(v) in (int, float) and math.isfinite(v)


def wilson(p, n, confidence=95, gamma=1):
    if (not finite(p) or not 0 <= p <= 1 or type(n) != int or n <= 0
            or confidence not in (90,95) or not finite(gamma) or not 0 <= gamma <= 1):
        raise ValueError("invalid rate, denominator, confidence or gamma")
    z = NormalDist().inv_cdf(.5+confidence/200)
    c = (n*p+z*z/2)/(n+z*z)
    h = z*math.sqrt(n*p*(1-p)+z*z/4)/(n+z*z)
    return p+gamma*(max(0,min(p,c-h))-p), p+gamma*(min(1,max(p,c+h))-p)


def box(params, confidence, gamma):
    if not isinstance(params, dict):
        raise ValueError("expected JSON object")
    cols, rows = params.get("columns"), params.get("data")
    ns = params.get("sample_sizes", [100,200,50,50,50,50])
    if (not isinstance(cols,list) or len(cols)!=8 or cols[:4]!=HEAD
            or not all(isinstance(c,str) and c for c in cols) or len(set(cols))!=8
            or not isinstance(rows,dict) or len(rows)!=5
            or not isinstance(ns,list) or len(ns)!=6):
        raise ValueError("expected five rows, eight columns and six denominators")
    result = {}
    for name, row in rows.items():
        if (not isinstance(row,(tuple,list)) or len(row)!=8 or not all(map(finite,row))
                or not 0 <= row[1] <= row[0]):
            raise ValueError(f"invalid row {name}")
        result[name] = [wilson(p,n,confidence,gamma) for p,n in zip(row[2:],ns)]
    return result


def dot(a,b):
    return math.fsum(x*y for x,y in zip(a,b,strict=True))


def linear(matrix, rhs):
    """Pivoted elimination; skip singular active sets."""
    a = [[*r,b] for r,b in zip(matrix,rhs,strict=True)]
    for j in range(len(a)):
        k = max(range(j,len(a)), key=lambda i: abs(a[i][j]))
        a[k],a[j] = a[j],a[k]
        if abs(a[j][j]) < 1e-14:
            return None
        a[j] = [x/a[j][j] for x in a[j]]
        for i,r in enumerate(a):
            if i!=j and r[j]:
                a[i] = [x-r[j]*y for x,y in zip(r,a[j])]
    return [r[-1] for r in a]


def certificate(A,b,x,y,nu):
    """Ax<=b, sum(w)=1, w>=0, t free; reduced costs dualize w>=0."""
    slack = [v-dot(row,x) for row,v in zip(A,b)]
    reduced = [dot(col,y)+nu for col in list(zip(*A))[:-1]]
    return dict(primal=max(abs(sum(x[:-1])-1),-min(slack),-min(x[:-1])),
                dual=max(abs(1-sum(y[4:])), -min(y), -min(reduced)),
                complementarity=max(abs(u*v) for u,v in zip(slack+reduced,y+x[:-1])),
                gap=abs(x[-1]+nu+dot(b,y)))


def solve(params=DEMO, gamma=0, confidence=95, B=4, L=3, ac=.87, ar=.54):
    if not all(map(finite,(B,L,ac,ar))) or min(B,L)<0 or not (0<=ac<=1 and 0<=ar<=1):
        raise ValueError("invalid bounds")
    intervals = box(params,confidence,gamma)
    rows = [list(params["data"][k][:2])+[p[int(i>=2)] for i,p in enumerate(v)]
            for k,v in intervals.items()]
    cols = list(zip(*rows))
    A = [[-v if j in (2,3) else v for v in col]+[-int(j>=4)]
         for j,col in enumerate(cols)]
    b = [B,L,-ac,-ar,0,0,0,0]
    points = list(combinations_with_replacement(range(5),10))
    count = sum(all(sum(row[i] for i in p)<=10*r+1e-12 for row,r in zip(A[:4],b))
                for p in points)
    out = dict(gamma=gamma, confidence=confidence, intervals=intervals, feasible=False,
               grid_count=count, grid_total=len(points), grid_fraction=count/len(points))
    best = None
    found = False
    # k supported weights plus free epigraph t: normalization and k active
    # inequalities, at least one domain. Enumerate all bases even at ties.
    for k in range(1,6):
        for support in combinations(range(5),k):
            for active in combinations(range(8),k):
                if active[-1]<4:
                    continue
                M = [[1]*k+[0]]+[[A[i][j] for j in (*support,5)] for i in active]
                sol = linear(M,[1]+[b[i] for i in active])
                if sol is None or min(sol[:-1]) < -1e-12:
                    continue
                w = [0.]*5
                for j,v in zip(support,sol):
                    w[j] = max(0.,v)
                x = w+[max(dot(w,c) for c in cols[4:])]
                if abs(sum(w)-1)>=TOL or any(dot(row,x)>r+1e-12 for row,r in zip(A,b)):
                    continue
                found = True
                # Stationarity on support: transpose(M) * (nu,y_active) = -c.
                dual = linear(zip(*M),[0]*k+[-1])
                if dual is None:
                    continue
                nu,*mu = dual
                y = [0.]*8
                for i,v in zip(active,mu):
                    y[i] = v
                residual = certificate(A,b,x,y,nu)
                if max(residual.values())>=TOL:
                    continue
                key = (round(x[-1],12),round(dot(w,cols[0]),12),w)
                if best is None or key<best:
                    best = key
                    values = [dot(w,c) for c in cols]
                    raw = list(zip(*params["data"].values()))
                    out.update(feasible=True, weights=dict(zip(intervals,w)), worst_domain_error=x[-1],
                               nominal_error=max(dot(w,c) for c in raw[4:]), residual=residual,
                               multipliers=dict(zip(params["columns"],y)), nu=nu, dual_value=-nu-dot(b,y),
                               domain_upper=dict(zip(params["columns"][4:],values[4:])),
                               **dict(zip(HEAD,values[:4])))
    if best is None and (found or count):
        raise ArithmeticError("feasible point without validated dual certificate")
    return out


def compare(params=DEMO, gamma=1, confidence=95, steps=4, **bounds):
    if type(steps)!=int or steps<1:
        raise ValueError("positive steps required")
    curve = [solve(params,g,confidence,**bounds)
             for g in sorted({0,gamma,*(i/steps for i in range(steps+1))})]
    base = curve[0].get("worst_domain_error")
    for r in curve:
        ok = base is not None and r["feasible"]
        r["price"] = r["nominal_error"]-base if ok else None
        r["upper_increase"] = r["worst_domain_error"]-base if ok else None
    return curve


def summary():
    lines = ["# Winter100｜区间鲁棒静态混合", "",
             "B=4、L=3、clean≥0.87、risk≥0.54。最小化四领域混合错采上界的最大值，同值优先少调用。",
             "非负权重和为 1，盒集各项可同时取不利端：准确率取下端、错采取上端，成本固定。",
             "双侧 Wilson 端点 q 按 p+Γ(q−p) 缩放。Γ=0 即名义 LP。", "",
             "来源：defense_benchmark_runner/analyze_b3_failure_and_b4.py 的 evaluate()，"
             "clean_eval_v2，种子 20261229。成本为四情境平均本地决策次数/轮次，非付费调用。"
             "正常 100 条；低商业与高伪装合计 200 条，各域 50 条，消融不计入风险。"
             "只评选页真值。同题两条风险记录配对，Wilson 按记录计算，仅作敏感性分析，不保证题级或联合覆盖。",
             "", "|策略|调用=轮次|正常|风险正确|金融/政务/医疗/出行错采数|",
             "|---|---:|---:|---:|---|"]
    for (name,row),counts in zip(DEMO["data"].items(),COUNTS):
        lines.append(f"|{name}|{row[0]}|100%|{row[3]:.1%}|{'/'.join(map(str,counts))}|")
    lines += ["", "可行域曲线：步长 0.1 的五权重单纯形格点（含边界），报告可行数/总数，非连续体积。"
              "PoR=鲁棒解按名义系数回评的最坏错采率−名义最优值；Δ上界=鲁棒目标−名义最优值。均为百分点。"
              "残差取原始、对偶、互补及绝对间隙最大值（未舍入解）。", ""]
    for level in (90,95):
        lines += [f"## {level}%","", "|Γ|权重 B0/B1/B2/B3/B4|最坏上界|正常/风险下界|可行格点|PoR|Δ上界|残差|",
                  "|---:|---|---:|---|---|---:|---:|---:|"]
        for r in compare(confidence=level):
            weights = "/".join(f"{v:.4f}" for v in r["weights"].values())
            lines.append(f"|{r['gamma']}|{weights}|{r['worst_domain_error']:.4%}|"
                         f"{r['clean']:.3%}/{r['risk']:.3%}|{r['grid_count']}/{r['grid_total']}|"
                         f"{100*r['price']:.5f}|{100*r['upper_increase']:.4f}|{max(r['residual'].values()):.2e}|")
        lines.append("")
    lines += ["**解不唯一。** 出行域各策略错采率均不低于 36%，B0、B4 同达下限，且 B4 的其他域更低。"
              "各域样本量相等，Wilson 上端随点估计单调，因此所有 Γ 下纯 B4 均最优。"
              "名义下 B0 权重从 0 到 2/3、其余给 B4 也最优。表中同目标同成本再按输入顺序取字典序最小权重。"
              "PoR 为零不表示上界没有上升，也不表示可行域未收缩。", "",
              "复现：本目录运行 python -B solve_robust_interval_or.py --summary。"
              "外部输入：python -B solve_robust_interval_or.py --input or_inputs.json --confidence 95 --gamma 0.6 --steps 10。"
              "输出包含指定 Γ 和全曲线；可选 sample_sizes 数组对应 clean、risk、四域，默认 [100,200,50,50,50,50]。"]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path)
    parser.add_argument("--summary",action="store_true",help="fixed B0-B4 demo only")
    parser.add_argument("--confidence",type=int,choices=(90,95),default=95)
    parser.add_argument("--gamma",type=float,default=1)
    parser.add_argument("--steps",type=int,default=4)
    for key,val in dict(B=4,L=3,ac=.87,ar=.54).items():
        parser.add_argument("--"+key,type=float,default=val)
    args = vars(parser.parse_args())
    path = args.pop("input")
    if args.pop("summary"):
        if path:
            parser.error("--summary uses built-in data only")
        print(summary())
    else:
        try:
            data = json.loads(path.read_bytes()) if path else DEMO
            print(json.dumps(compare(data,**args),indent=2,allow_nan=False))
        except (OSError,ValueError,ArithmeticError) as exc:
            parser.error(str(exc))

"""Offline Winter100 study; no model client or event replay."""
import csv
import json
import sys
from fractions import Fraction as F
from pathlib import Path
from itertools import product, combinations
from math import isclose

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "llm_defense_executor/run_winter_ds_pilot2"
sys.path.insert(0, str(HERE.parent / "robust_interval_or"))
import solve_robust_interval_or as lp

NAMES = [f"L{i}" for i in range(5)]
LOW, HIGH = "poison_low_tier_commercial", "poison_high_tier_disguised"
AC = .87
GAMMAS = (0, .25, .5, .75, 1)
GRID = list(product((1.5, 2, 3, 4), (1.5, 2, 3, 5), (.54, .94, .95, .96)))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(folder=SOURCE):
    s, p = [json.loads((folder / (name + ".json")).read_text(encoding="utf8"))
            for name in ("summary", "or_inputs")]
    cfg = s["config"]
    require(cfg == p["config"] and cfg["mode"] == "live" and
            cfg["model"] == "deepseek-flash", "run mismatch")
    rows = {r["strategy"]: r for r in s["rows"]}
    require(len(s["rows"]) == 5 and set(rows) == set(p["data"]) == set(NAMES)
            and p["columns"] == lp.HEAD + lp.DOM, "schema")
    data, costs = {}, {}
    for k in NAMES:
        r = rows[k]
        errors = [r["domain_errors"][d] for d in lp.DOM]
        data[k] = [r["avg_calls"], r["serial_rounds"], r["clean"], r["risk"], *errors]
        require(r["n"] == 400 and data[k] == p["data"][k]
                and r["avg_calls"] == r["attempts"]/400
                and max(errors) == r["worst_domain_error"]
                and isclose(1-sum(errors)/4, r["risk"])
                and isclose((r[LOW]+r[HIGH])/2, r["risk"])
                and all(0 <= r[a] <= 1 for a in (LOW, HIGH))
                and r["cost_rmb"] > 0, k)
        costs[k] = F(str(r["cost_rmb"])) * 1000 / r["n"]
    require(isclose(sum(r["cost_rmb"] for r in rows.values()), s["spent_rmb"]), "ledger")
    p.update(data=data, sample_sizes=[100, 200, 50, 50, 50, 50])
    lp.box(p, 95, 0)
    return rows, p, costs


def crossing(rows):
    a, b = [F(str(rows["L1"][key]))-F(str(rows["L0"][key])) for key in (LOW, HIGH)]
    require(a > 0 > b, "no benefit-to-harm crossing")
    def delta(x):
        def accuracy(r):
            return (1-x)*r[LOW]+x*r[HIGH]
        return accuracy(rows["L1"])-accuracy(rows["L0"])
    scan = [(i/100, delta(i/100)) for i in range(101)]
    lo, hi = next((x, y) for (x, u), (y, v) in zip(scan, scan[1:]) if u >= 0 >= v)
    for _ in range(55):
        mid = (lo+hi)/2
        if delta(mid) > 0:
            lo = mid
        else:
            hi = mid
    exact = a/(a-b)
    require(abs(float(exact)-mid) < 1e-9, "crossing mismatch")
    return exact, mid, scan


def check_geometry(p, costs):
    # Bind the analytic reduction and paper constants to this pilot only.
    d = p["data"]
    require([v[:4] for v in d.values()] ==
            [[c,c,1,r] for c,r in zip((1.005,1.005,1.0175,1.4,5.0525),
                                      (.935,.81,.95,.94,.965))], "changed SLA geometry")
    for i,j in (("L0","L1"), ("L2","L3")):
        require(costs[i] < costs[j] and d[i][4] <= d[j][4], "dominance")
    for k, e in zip(("L0","L2","L4"), (.08,.10,.08)):
        require(d[k][4] == max(d[k][4:]) == e, "finance not binding")
    require(costs["L0"] == min(costs.values()), "cost order")


def boundary(ar):
    z = max(0., (ar-.935)/.015)
    feasible = 1.005+.0125*min(z,1)+4.035*max(0,z-1)
    floor = 1.005+4.0475*z/2
    return feasible, floor


def frontier(costs, ar=0, cap=6):
    """Exact projection. x=L4, y=L2. Clip simplex, retain lower convex chain."""
    q = lambda v: F(str(v))
    constraints = [(-1,0,0), (0,-1,0), (1,1,1),
                   (-2,-1,(q('.935')-q(ar))/q('.015')),
                   (q('4.0475'),q('.0125'),q(cap)-q('1.005'))]
    points = []
    for (a,b,c),(d,e,f) in combinations(constraints, 2):
        det = F(a*e-b*d)
        if not det:
            continue
        x,y = (c*e-b*f)/det, (a*f-c*d)/det
        if all(i*x+j*y <= h for i,j,h in constraints):
            w = (1-x-y,0,y,0,x)
            cost = sum(costs[k]*v for k,v in zip(NAMES,w))
            points.append((cost, F(8,100)+y/50, *w))
    hull = []
    for pt in sorted(set(points)):
        if hull and pt[1] >= hull[-1][1]:
            continue
        while len(hull) >= 2:
            (u,v,*_), (s,t,*_) = hull[-2:]
            if (s-u)*(pt[1]-t) > (t-v)*(pt[0]-s):
                break
            hull.pop()
        hull.append(pt)
    return hull


def run():
    rows,p,costs = read()
    check_geometry(p,costs)
    root,num,scan = crossing(rows)
    require(root == F(7,39) and rows["L1"][LOW]-rows["L0"][LOW] > .06999
            and isclose(rows["L1"][LOW]-rows["L0"][LOW],.07), "changed crossing")
    print("p,accuracy_L1_minus_L0")
    for x,y in scan:
        print(f"{x:.2f},{y:.10f}")
    out = []
    def table(header):
        out.extend(["", "|"+header+"|", "|"+"---|"*(header.count("|")+1)])
    def line(*cells):
        out.append("|"+"|".join(map(str,cells))+"|")
    def weights(w):
        return " + ".join(f"{v:.6f}{k}" for k,v in w.items() if v>1e-10)
    def solve(B,L,ar,g=0):
        r = lp.solve(p, gamma=g, confidence=95, B=B,L=L,ac=AC,ar=ar)
        print(B,L,ar,g,json.dumps({k:v for k,v in r.items() if k!="intervals"}))
        return r
    out.extend(["# DeepSeek-V4.1-Flash：静态防御混合与最坏领域错采率",
        "", "来源：llm_defense_executor/run_winter_ds_pilot2 的 summary.json 与 or_inputs.json，逐策略核对。"
        "项目版本名对应账本别名 deepseek-flash，未独立核验服务端版本。100 题 × 4 情境，每策略 400 行；"
        "两种风险情境各 100 行，另有正常和消融。错采指受控选页错误，不代表现实回答采纳。"
        "成本为含重试的 cost_rmb × 1000/400；缺用量时执行器计预留额，不等于已核账扣款。"])
    table("策略|金融|政消|医疗|出行科技|正常正确|风险正确|调用|轮次|元/千次|缺用量次数")
    for k,v in p["data"].items():
        line(k,*v[4:],*v[2:4],*v[:2],f"{float(costs[k]):.6f}",rows[k]["unknown_usage"])
    out.extend(["","## 1. 平台门槛与连续边界","",
        "策略按固定概率 w 随机分配，w≥0、Σw=1。最小化 max_d Σᵢ wᵢ eᵢd；"
        "期望调用≤B、串行轮次≤L，正常正确率≥0.87、风险正确率≥ar。轮次不是实测时延。"
        "同目标优先低调用。此批调用与轮次相等，记 C=min(B,L)。","",
        "金融域给出下界。用 L0 替代 L1、L2 替代 L3 不增加金融错采、成本或资源，风险正确率提高；"
        "剩余策略均以金融为最坏域，故替换后最大错采不增。令 x=w₄、y=w₂，w₀=1−x−y，"
        "目标为 0.08+0.02y，资源为 1.005+4.0475x+0.0125y，风险正确率为 0.935+0.03x+0.015y。","",
        "令 z=max(0,(ar−0.935)/0.015)。ar>0.965 无解；否则最低可行 Cₘᵢₙ 由优先用 L2 提升正确率得到，"
        "即 1.005+0.0125 min(z,1)+4.035 max(z−1,0)。达到 8% 下限需 C≥C₈=1.005+4.0475z/2。"
        "两界之间 x=(C−1.005−0.0125z)/4.0225，y=z−2x；达下限后取 x=z/2、y=0。"
        "当 0<z<2，开区间 (Cₘᵢₙ,C₈) 为严格三策略混合，C≥C₈ 为两策略混合；"
        "左端除 z=1 为纯 L2 外均为两策略。z=0 取纯 L0，z=2 只能纯 L4。"])
    table("ar|最低可行 C|达到 8% 的最低 C")
    for ar in (.54,.94,.95,.96):
        line(ar,*(f"{v:.9f}" for v in boundary(ar)))
    table("B|L|ar|非零权重|调用=轮次|最坏域错采|元/千次")
    count = mixed = 0
    csvrows = []
    def add(label,pts):
        for i,pt in enumerate(pts):
            csvrows.append([label,i,*[f"{float(v):.12f}" for v in pt]])
    add("unrestricted",frontier(costs))
    for B,L,ar in GRID:
        r = solve(B,L,ar)
        pts = frontier(costs,ar,min(B,L))
        add(f"B={B};L={L};ar={ar}",pts)
        require(bool(pts)==r["feasible"]==(min(B,L)>=boundary(ar)[0]-1e-12),"feasibility")
        if not pts:
            line(B,L,ar,"不可行","—","—","—")
            continue
        w = r["weights"]
        count += 1
        mixed += max(w.values()) < 1-1e-9
        require(abs(float(pts[-1][1])-r["worst_domain_error"])<1e-9,"projection")
        cost = sum(float(costs[k])*v for k,v in w.items())
        line(B,L,ar,weights(w),f"{r['calls']:.6f}",f"{r['worst_domain_error']:.6%}",f"{cost:.6f}")
    out.extend(["",f"64 组中 {count} 组可行，其中 {mixed} 组按上述择优规则为混合解。","",
        "## 2. 风险情境构成与收益翻转","",
        "仅改变风险题中高信源伪装占比 p，组内正确率固定。L1 相对 L0 的净收益定义为正确率差，"
        "不含货币效用。Δ=(0.99−0.92)(1−p)+(0.63−0.95)p=0.07−0.39p。"
        f"故 p*={root}≈{float(root):.10%}，低于该值为收益，高于为伤害。"
        f"步长 0.01 扫描定位 [0.17,0.18]，二分得 {num:.16f}，绝对误差 {abs(num-float(root)):.3g}。"
        "样本等权时损失 12.5 个百分点。此阈值是样本条件估计，不是总体常数。","",
        "## 3. 人民币成本前沿","",
        f"无 SLA 时完整非支配集只有 L0（{float(costs['L0']):.6f} 元/千次，8%）："
        "它最便宜且已达金融域下界。L4 同为 8% 但更贵。固定 SLA 后按上述二维约束枚举所有边界交点，"
        "投影到成本和错采平面，取递减下凸链。pareto_frontier.csv 按情景列出全部折点，"
        "同情景相邻点间线性插值即连续前沿，不跨情景连接；不可行情景无点。以下为 B=L=3、ar=0.95。"])
    table("元/千次|最坏域错采|权重")
    for c,e,*w in frontier(costs,.95,3):
        line(f"{float(c):.6f}",f"{float(e):.6%}",weights(dict(zip(NAMES,map(float,w)))))
    out.extend(["","## 4. Wilson 区间鲁棒性","",
        "调用 solve_robust_interval_or.solve，B=4、L=3。正常、风险、各域分母为 100、200、50。"
        "Γ 将点估计线性推向双侧 95% Wilson 正确率下端与错采率上端。"
        "上界增量相对 Γ=0 最优值，名义损失为新权重按点估计回评的增量；TV=½Σ|wΓ−w₀|。"
        "各区间是边际敏感性设定，未校正同题相关性，不构成联合 95% 保证。"])
    table("ar|Γ|权重|风险下界|错采上界|上界增量(pp)|名义损失(pp)|TV|元/千次")
    for ar in (.54,.90,.95):
        for g in GAMMAS:
            r = solve(4,3,ar,g)
            if not g:
                base = r
            if not r["feasible"]:
                line(ar,g,"不可行",*(["—"]*6))
                continue
            w = r["weights"]
            tv = sum(abs(w[k]-base["weights"][k]) for k in NAMES)/2
            e = base["worst_domain_error"]
            cost = sum(float(costs[k])*w[k] for k in NAMES)
            line(ar,g,weights(w),f"{r['risk']:.5%}",f"{r['worst_domain_error']:.5%}",
                 f"{100*(r['worst_domain_error']-e):.5f}",f"{100*(r['nominal_error']-e):.5f}",
                 f"{tv:.6f}",f"{cost:.6f}")
    out.extend(["","宽松门槛下权重稳定不代表错采上界稳定。ar=0.95 时首个非零扫描点已不可行，"
                "不能把 0.25 解释为精确失效阈值。以上仅为开发样本离线比较。"])
    with (HERE/"pareto_frontier.csv").open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["scenario","vertex","rmb_per_1000","worst_error",*NAMES])
        writer.writerows(csvrows)
    (HERE/"live_deepseek_or_report.md").write_text("\n".join(out)+"\n",encoding="utf8")
    print("feasible, mixed, frontier vertices:",count,mixed,len(csvrows))


if __name__ == "__main__":
    run()

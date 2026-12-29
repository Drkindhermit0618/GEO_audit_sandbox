"""Frozen nominal optima: exact interval stress test; python -B robust_check.py."""
from collections import Counter
import sensitivity_frontier as sf

RHO = .20
DELTA = .05


def bound(p, b, limit, traffic, error):
    # Independent relative perturbations per strategy and group.
    # All mixture weights are nonnegative; the all-up corner is attainable.
    shift = RHO * traffic
    calls = p.calls + shift*abs(p.dc_drho)
    rounds = p.rounds + shift*abs(p.dd_drho)
    mean = (p.H+p.L)/2
    risk = p.risk-error*mean
    margins = dict(B=b-calls, L=limit-rounds, clean=p.clean-.87, risk=risk-.54)
    bad = [k for k,v in margins.items() if v < -sf.EPS]
    ceilings = [RHO+(cap-use)/slope for cap,use,slope in
                ((b,p.calls,p.dc_drho),(limit,p.rounds,p.dd_drho)) if slope > sf.EPS]
    return dict(policy=p.policy, nominal=p.error, lower=p.error*(1-error),
                upper=p.error*(1+error), drift_pp=100*p.error*error,
                B_required=calls, L_required=rounds, clean=p.clean, risk_min=risk,
                rho_max=min([1.,*ceilings]),
                relative_error_limit=(p.risk-.54)/mean if mean else None,
                violations="+".join(bad) or "none",
                traffic_feasible=int(not ({"B","L"} & set(bad))),
                error_feasible=int("risk" not in bad),
                joint_feasible=int(not bad))


def main():
    data = sf.inputs()
    for a,u,h,l in data.values():
        for acc,err in ((a,h),(u,l)):
            assert acc+err <= 1+sf.EPS and acc >= DELTA*err
    rows = []
    for (b,limit,c,e), pair in sf.grid(data):
        for family,p in zip(("static","dynamic"),pair):
            if not p:
                continue
            assert min(p.dc_drho,p.dd_drho) >= 0
            r = bound(p,b,limit,DELTA,DELTA)
            assert bound(p,b,limit,0,0)["joint_feasible"]
            assert r["traffic_feasible"] == (r["rho_max"] >= .21-sf.EPS)
            assert r["error_feasible"] == (r["relative_error_limit"] >= DELTA-sf.EPS)
            rows.append(dict(B=b,L=limit,c=c,epsilon=e,family=family,
                             nominal_winner=sf.winner(*pair),**r))
            if (b,limit,c,e)==(4,3,0,0):
                print(family,r)
                assert r["traffic_feasible"] and r["violations"] == "risk"
                expected = (53/96 - .05*(10/48+4/9)/2 if family=="static"
                            else 52/96 - .05*(8/48+19.25/48)/2)
                assert abs(r["risk_min"]-expected) < sf.EPS
    print(Counter((r["family"],r["violations"]) for r in rows))
    sf.write("robust_bounds.csv", rows)


if __name__ == "__main__":
    main()

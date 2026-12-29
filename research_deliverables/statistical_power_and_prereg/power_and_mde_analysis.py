"""Exact paired power and marginal Wilson precision; no observations required."""
import csv
import math
import random
from pathlib import Path
from statistics import NormalDist

SEED = 20270101
ALPHA, TARGET = 0.05, 0.8
OUT = Path(__file__).with_name("mde_and_ci_table.csv")
Z = NormalDist().inv_cdf(1 - ALPHA / 2)


def wilson(n, p):
    return Z * math.sqrt(p * (1-p) / n + Z**2 / (4*n*n)) / (1 + Z**2/n)


def critical(d):
    """Largest lower-tail count with doubled exact tail <= 1/120."""
    total = 0
    for k in range(d//2 + 1):
        total += math.comb(d, k)
        if 240 * total > 2**d:
            return k - 1
    raise ArithmeticError(d)


def power_curve(n, q):
    # Mix conditional rejection probabilities over random discordance counts.
    terms = []
    for d in range(n+1):
        weight = math.comb(n,d) * q**d * (1-q)**(n-d)
        for k in range(critical(d)+1):
            terms.append((weight * math.comb(d,k), k, d-k))

    def power(delta):
        t = (1 + delta/q) / 2
        return math.fsum(w * (t**a * (1-t)**b + t**b * (1-t)**a)
                         for w,a,b in terms)
    return power


def solve(n, q):
    power = power_curve(n,q)
    peak = power(q)
    if peak < TARGET:
        return None, peak
    lo, hi = 0., q
    for _ in range(48):
        mid = (lo + hi)/2
        if power(mid) >= TARGET:
            hi = mid
        else:
            lo = mid
    return hi, peak


def main():
    random.seed(SEED)  # Enumeration is deterministic; no Monte Carlo draws.
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("kind,n,p,wilson95_halfwidth,q,alpha_family,alpha_step1,target_power,mde_abs,max_power,status".split(","))
        for n in (100,25):
            for i in range(5,51,5):
                p = i/100
                w.writerow(["Wilson",n,f"{p:.2f}",f"{wilson(n,p):.10f}","","","","","","",""])
            for i in (*range(5,51,5),60,70,80,90,100):
                q = i/100
                mde, peak = solve(n,q)
                w.writerow(["McNemar",n,"","",f"{q:.2f}",ALPHA,ALPHA/6,TARGET,
                            "NA" if mde is None else f"{mde:.10f}",f"{peak:.10f}",
                            "unattainable" if mde is None else "attainable"])
    print(OUT.name, "20 Wilson + 30 McNemar scenarios")


if __name__ == "__main__":
    main()

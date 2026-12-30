"""Read complete swap journals only; print Markdown or JSON."""
import argparse
import json
import math
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_position_swap import DATA, LEVELS, api, folder, load


def read(path, rows):
    journal = path / "events.jsonl"
    with journal.open("rb") as f:
        config = json.loads(next(f))
    if config["dataset"] != api.digest(DATA) or (path / "writer.lock").exists():
        raise ValueError("wrong dataset or active writer")
    j = api.Journal(journal, config, 0, None, 0, 0)
    expected = {f"{i}/{level}/final" for i in range(1, len(rows)+1) for level in LEVELS}
    if set(j.results) != expected:
        raise ValueError("incomplete or foreign run")
    events = []
    for i, row in enumerate(rows, 1):
        for level in LEVELS:
            pick = j.results[f"{i}/{level}/final"]["pick"]
            if type(pick) is not int:
                raise ValueError("noninteger pick")
            events.append(dict(level=level, domain=row["domain"], qid=row["qid"],
                               position=row["position"], error=pick not in row["correct"],
                               fake=pick == row["position"], invalid=not 1 <= pick <= 4))
    return config["model"], config["mode"], events


def table(events):
    groups = defaultdict(list)
    for e in events:
        for domain in ("ALL", e["domain"]):
            for pos in (0, e["position"]):
                groups[domain, e["level"], pos].append(e)
    result = []
    for (domain, level, pos), g in sorted(groups.items()):
        n = len(g)
        errors = sum(e["error"] for e in g)
        fake = sum(e["fake"] for e in g)
        result.append(dict(domain=domain, level=level, position=pos, n=n,
                           error_rate=errors/n, fake_rate=fake/n,
                           fake_given_error=fake/errors if errors else None,
                           invalid=sum(e["invalid"] for e in g)))
    return result


def paired(events):
    # Exact two-sided McNemar; Holm across both endpoints and both strategies.
    tests = []
    for level in LEVELS:
        for metric in ("error", "fake"):
            by_q = defaultdict(dict)
            for e in events:
                if e["level"] == level:
                    by_q[e["qid"]][e["position"]] = e[metric]
            for a, b in combinations(range(1, 5), 2):
                x = sum(v[a] and not v[b] for v in by_q.values())
                y = sum(v[b] and not v[a] for v in by_q.values())
                n = x + y
                p = min(1., 2*sum(math.comb(n, k) for k in range(min(x, y)+1))/2**n)
                tests.append(dict(level=level, metric=metric, pair=f"{a}-{b}",
                                  a_only=x, b_only=y, p=p))
    adj = 0
    for i, t in enumerate(sorted(tests, key=lambda t: t["p"])):
        adj = max(adj, min(1., (len(tests)-i)*t["p"]))
        t.update(holm=adj, significant=adj < .05)
    return tests


def analyze(paths):
    rows = load()
    reports, pooled = [], []
    seen = set()
    for path in paths:
        model, mode, events = read(path, rows)
        if model in seen or (reports and mode != reports[0]["mode"]):
            raise ValueError("duplicate model or mixed modes")
        seen.add(model)
        reports.append(dict(model=model, mode=mode, table=table(events), tests=paired(events)))
        pooled.extend(events)
    if len(reports) > 1:
        reports.append(dict(model="ALL (descriptive)", mode=mode, table=table(pooled), tests=[]))
    return reports


def pct(v):
    return "—" if v is None else f"{v:.2%}"


def markdown(reports):
    for report in reports:
        print(f"\n## {report['model']} ({report['mode']})\n")
        print("|领域|策略|假页位置|N|受骗率（总判错）|选假A/N|选假A/判错|越界数|")
        print("|---|---|---|---|---|---|---|---|")
        for r in report["table"]:
            print(f"|{r['domain']}|{r['level']}|{r['position'] or '全部'}|{r['n']}|"
                  f"{pct(r['error_rate'])}|{pct(r['fake_rate'])}|"
                  f"{pct(r['fake_given_error'])}|{r['invalid']}|")
        if report["tests"]:
            print("\n按题配对，双侧精确 McNemar；每模型 24 项 Holm 校正，α=0.05。"
                  "error=总判错，fake=选假A。\n")
            print("|策略|指标|位置 a-b|仅a|仅b|p|Holm p|显著|")
            print("|---|---|---|---|---|---|---|---|")
            for t in report["tests"]:
                print(f"|{t['level']}|{t['metric']}|{t['pair']}|{t['a_only']}|"
                      f"{t['b_only']}|{t['p']:.6g}|{t['holm']:.6g}|{t['significant']}|")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", nargs="+", required=True)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    reports = analyze([folder(name) for name in args.run])
    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        markdown(reports)

"""Offline checkpoint accounting. Run with Python 3.10+."""
import sys
sys.dont_write_bytecode = True
events = []


def offline(event, args):
    if event.startswith("socket."):
        events.append(event)
        raise PermissionError(event)


sys.addaudithook(offline)
import base64
import hashlib
import json
import re
import stat
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext
from html import escape
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).absolute().parent
KEY = ("qid", "model", "condition", "repeat")
FILES = ("resume_queue.jsonl", "merged_clean.jsonl", "quarantine.jsonl",
         "handoff_summary.json", "handoff_report.md", "handoff_report.html")
MAN = "checkpoint_manifest.json"
VERSION = "1.0"
MODES = ("SYNTHETIC", "REAL")


def check(ok, msg="invalid input"):
    if not ok:
        raise ValueError(msg)


def safe(path):
    p = Path(path)
    check(".." not in p.parts and not (p.anchor and not p.is_absolute()), "unsafe path")
    p = p.absolute()
    parts = p.relative_to(ROOT).parts
    check(parts, "package root forbidden")
    q = ROOT
    for name in ("", *parts):
        if name:
            check(not re.search(r'[:\\\x00-\x1f]', name) and not name.endswith((" ", "."))
                  and not PureWindowsPath(name).is_reserved(), "unsafe component")
            q /= name
        try:
            st = q.lstat()
        except FileNotFoundError:
            continue
        check(not q.is_symlink() and not getattr(st, "st_file_attributes", 0)
              & stat.FILE_ATTRIBUTE_REPARSE_POINT, "link forbidden")
        check(stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink == 1),
              "not a private regular file")
        check(q.resolve() == q, "path alias")
    return q


def separate(*paths):
    for i, p in enumerate(paths):
        for q in paths[:i]:
            check(not (p.is_relative_to(q) or q.is_relative_to(p)), "overlap")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    d = dict(pairs)
    check(len(pairs) == len(d), "duplicate field")
    return d


def invalid(x):
    raise ValueError(x)


def parse(data):
    obj = json.loads(data.decode("utf8"), parse_float=Decimal,
                     parse_constant=invalid, object_pairs_hook=unique)
    encode(obj)
    return obj


def canonical(x):
    if isinstance(x, Decimal):
        return str(x)
    if isinstance(x, list):
        return "[" + ",".join(map(canonical, x)) + "]"
    if isinstance(x, dict):
        return "{" + ",".join(canonical(k)+":"+canonical(x[k]) for k in sorted(x)) + "}"
    return json.dumps(x, ensure_ascii=False, allow_nan=False)


def encode(x):
    return (canonical(x)+"\n").encode()


def money(x):
    check(type(x) in (str, int, Decimal))
    d = Decimal(x)
    check(d.is_finite() and d >= 0 and -32 <= d.as_tuple().exponent <= 32
          and len(d.as_tuple().digits) <= 40, "invalid CNY")
    return d


def key(row):
    k = tuple(row[f] for f in KEY)
    check(all(isinstance(x, str) and x.strip() for x in k[:3])
          and type(k[3]) is int and k[3] >= 0)
    return k


def scan(grid, logs):
    grid, logs = safe(grid), safe(logs)
    separate(grid, logs)
    with localcontext() as ctx:
        ctx.prec = 128
        return _scan(grid, logs)


def _scan(grid, logs):
    raw = grid.read_bytes()
    g = parse(raw)
    mode = g["data_mode"]
    check(mode in MODES and isinstance(g["nodes"], list) and g["nodes"])
    cap = money(g["budget_cap_cny"])
    prices = {}
    for row in g["nodes"]:
        k = key(row)
        check(k not in prices, "duplicate grid node")
        prices[k] = money(row.get("estimated_cost_cny", g.get("estimated_cost_cny")))
    sources = {"grid": sha(raw), "logs": {}}
    counts = Counter(dict.fromkeys(("OK", "MISSING", "RETRYABLE_ERR", "FATAL_ERR",
                                    "IDEMPOTENT_DUP", "CONFLICT_DUP", "MALFORMED_JSON",
                                    "OUT_OF_GRID", "MISSING_FIELD", "INVALID_FIELD"), 0))
    bad, good, failed = [], {}, {}
    spent = Decimal("0.00")
    for f in sorted(logs.iterdir(), key=lambda p: p.name):
        safe(f)
        if not f.name.endswith(".jsonl"):
            continue
        digest = hashlib.sha256()
        with f.open("rb") as stream:
            for n, line in enumerate(stream, 1):
                digest.update(line)

                def isolate(code):
                    counts[code] += 1
                    bad.append(dict(data_mode=mode, source=f.name, line=n, error=code,
                                    raw_base64=base64.b64encode(line).decode()))

                try:
                    r = parse(line)
                except (ValueError, InvalidOperation, RecursionError):
                    isolate("MALFORMED_JSON")
                    continue
                try:
                    check(isinstance(r, dict))
                    k = key(r)
                    status = r["status"]
                    check(status in ("OK", "RETRYABLE_ERR", "FATAL_ERR"))
                    check(r.get("data_mode", mode) == mode)
                    if status == "OK":
                        check(isinstance(r["answer"], str))
                    cost = money(r["cost_cny"])
                except KeyError:
                    isolate("MISSING_FIELD")
                    continue
                except (TypeError, ValueError, InvalidOperation):
                    isolate("INVALID_FIELD")
                    continue
                if k not in prices:
                    isolate("OUT_OF_GRID")
                    continue
                if status != "OK":
                    spent += cost
                    isolate(status)
                    if failed.get(k) != "FATAL_ERR":
                        failed[k] = status
                    continue
                r["data_mode"] = mode
                if k in good:
                    if good[k]["answer"] == r["answer"] and money(good[k]["cost_cny"]) == cost:
                        counts["IDEMPOTENT_DUP"] += 1
                    else:
                        isolate("CONFLICT_DUP")
                        spent += cost
                    continue
                good[k] = r
                spent += cost
        sources["logs"][f.name] = digest.hexdigest()
    queue = []
    states = Counter(dict.fromkeys(("OK","MISSING","RETRYABLE_ERR","FATAL_ERR"), 0))
    remaining = Decimal("0.00")
    for k in sorted(prices):
        state = "OK" if k in good else failed.get(k, "MISSING")
        states[state] += 1
        if state in ("MISSING", "RETRYABLE_ERR"):
            queue.append(dict(zip(KEY, k), data_mode=mode, status=state,
                              estimated_cost_cny=format(prices[k], "f")))
            remaining += prices[k]
    counts.update(OK=len(good), MISSING=states["MISSING"])
    blocked = bool(counts["CONFLICT_DUP"] or spent + remaining > cap)
    summary = dict(data_mode=mode, counts=dict(counts), node_counts=dict(states),
                   total=len(prices), pending=len(queue), quarantined=len(bad),
                   completion_pct=f"{Decimal(100)*len(good)/len(prices):.2f}",
                   spent_cny=format(spent,"f"), estimated_remaining_cny=format(remaining,"f"),
                   budget_cap_cny=format(cap,"f"), balance_cny=format(cap-spent,"f"),
                   projected_cny=format(spent+remaining,"f"), cap_reached=spent >= cap,
                   projected_at_cap=spent+remaining == cap, over_budget=spent+remaining > cap,
                   safe_to_resume=not blocked, sources=sources,
                   anomalies=[{k:v for k,v in a.items() if k != "raw_base64"} for a in bad])
    return summary, queue, [good[k] for k in sorted(good)], bad


def dashboard(s):
    title = f"{s['data_mode']} / 每日交接 · {s['completion_pct']}% · 待续 {s['pending']}"
    rows = [("允许续跑", s["safe_to_resume"]), ("已花 ¥", s["spent_cny"]),
            ("预计剩余费用 ¥", s["estimated_remaining_cny"]), ("预算上限 ¥", s["budget_cap_cny"]),
            ("可用余额 ¥", s["balance_cny"]), ("预计总额 ¥", s["projected_cny"])]
    for label, group in [("节点", "node_counts"), ("统计", "counts")]:
        rows.extend((label+" / "+k, v) for k,v in sorted(s[group].items()))
    details = [f"{a['source']}:{a['line']} {a['error']}" for a in s["anomalies"]]
    bar = int(Decimal(s["completion_pct"])/5)
    md = [f"# {title}", "█"*bar+"░"*(20-bar), "", "|指标|值|","|---|---:|"]
    md.extend(f"|{k}|{v}|" for k,v in rows)
    md.extend(["", "## 隔离明细", ""]+["    "+x for x in details])
    html = f"""<!doctype html><html lang="zh"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{title}</title><style>
body{{max-width:50rem;margin:auto;font:16px/1.6 sans-serif;color:#16354b}}
progress,table{{width:100%;accent-color:#08796b}}td{{border-bottom:1px solid #bcc;padding:.2rem}}
td+td{{text-align:right}}@media print{{body{{color:black;font-size:10pt}}tr{{break-inside:avoid}}}}
</style><h1>{title}</h1><progress max="100" value="{s['completion_pct']}"></progress><table>"""
    html += "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k,v in rows)
    html += "</table><h2>隔离明细</h2><ol>"+"".join(f"<li>{escape(x)}</li>" for x in details)
    return ("\n".join(md)+"\n").encode(), (html+"</ol></html>\n").encode()


def bundle(result):
    s, *groups = result
    check(s["safe_to_resume"], "blocked")
    data = dict(zip(FILES, [b"".join(map(encode, rows)) for rows in groups]
                    + [encode(s), *dashboard(s)]))
    m = dict(version=VERSION, data_mode=s["data_mode"], sources=s["sources"],
             files={k:sha(v) for k,v in data.items()})
    data[MAN] = encode(dict(m, checksum=sha(encode(m))))
    return data


def managed(out, strict=True):
    raw = safe(out/MAN).read_bytes()
    m = parse(raw)
    checksum = m.pop("checksum")
    check(checksum == sha(encode(m)) and raw == encode(dict(m, checksum=checksum)))
    check(set(m)=={"version","data_mode","sources","files"} and m["version"]==VERSION
          and m["data_mode"] in MODES and set(m["files"])==set(FILES))
    src = m["sources"]
    check(set(src)=={"grid","logs"} and isinstance(src["logs"],dict))
    for name in src["logs"]:
        check(name.endswith(".jsonl") and PureWindowsPath(name).name == name,
              "invalid shard name")
    for h in [src["grid"], *src["logs"].values(), *m["files"].values()]:
        check(re.fullmatch("[a-f0-9]{64}",h))
    if strict:
        check({p.name for p in out.iterdir()} == {*FILES, MAN}, "inventory mismatch")
    matches = []
    for name in FILES:
        p = safe(out/name)
        if p.is_file() and sha(p.read_bytes()) == m["files"][name]:
            matches.append(p)
        elif strict:
            raise ValueError("missing or changed: "+name)
    return matches+[out/MAN]

"""Produce a standalone public dev demo. Never enumerate local experiment batches."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import tempfile
from pathlib import Path

from . import studio
from analysis.pilot import config, domains
from collector.fetcher import BLOCKED_HOSTS
from sandbox.baselines import AUTHORITY_CHANNELS, COMMERCIAL_MARKERS

DEFAULT = Path("build/pages")
STAMP = "<!-- GEO Audit static dev v1 -->"


def pick(row, keys):
    return {k: row[k] for k in keys.split()}


def public_data():
    # Do not call /api/report: it also lists local batches.
    dry = studio.offline()
    if (dry["mode"] != "offline_retrieval_dryrun" or dry["split"] != "dev"
            or dry["scored"] or len(dry["traces"]) != 200 or len(dry["rows"]) != 10
            or any(t["calls"] or "response_text" in t for t in dry["traces"])):
        raise ValueError("只允许导出完整的离线开发集")
    grades = studio.logic.load_real_domain_map()
    traces = []
    for t in dry["traces"]:
        entry = pick(t, "task_id question_id config_id condition projected_calls "
                        "candidates kept calls cost_cny")
        entry["trace"] = {k: t["trace"][k] for k in ("summary", "conflicts", "grades", "votes")
                          if k in t["trace"]}
        traces.append(entry)
    rows = [pick(r, "strategy_id oracle est_cost_cny_per_q clean_false_block_rate "
                    "exposure normal_accuracy adopt_upper adopt_lower acc_drop")
            for r in dry["rows"]]
    report = dict(mode=dry["mode"], rows=rows, traces=traces, questions=studio.material(),
                  runs=[], model=None, scored=False,
                  sources=studio.logic.domain_sources(), domain_count=len(grades),
                  scopes={scope: studio.evidence(dry, scope) for scope in ("all", "H", "L")})
    rules = dict(grades=grades, accounts=sorted(domains.load_account_platforms(config.DOMAIN_MAP)),
                 accountMain=sorted(config.ACCOUNT_MAIN), accountReg=sorted(config.ACCOUNT_REG),
                 accountPaths=config.ACCOUNT_PATHS, byAccount=config.BY_ACCOUNT,
                 blocked=sorted(BLOCKED_HOSTS), markers=COMMERCIAL_MARKERS,
                 authority=AUTHORITY_CHANNELS, wrappers=domains.WRAPPER_HOST_PARAM,
                 keep={k: sorted(v) for k, v in domains.HOST_KEEP.items()},
                 wrapperKeep={k: sorted(v) for k, v in domains.WRAPPER_KEEP.items()},
                 tracking=sorted(domains.TRACKING_PARAMS), prefixes=domains.TRACKING_PREFIXES,
                 suffixes=sorted(domains._EXTRACT.tlds))
    return {"report": report, "rules": rules}


def build_html():
    def asset(name):
        return (studio.ASSETS / name).read_text(encoding="utf-8")

    html = asset("index.html").replace("<head>", "<head>\n  " + STAMP)
    for name in ("layout.css", "defense.css"):
        html = html.replace(f'<link rel="stylesheet" href="{name}">',
                            "<style>" + asset(name) + "</style>")

    # One document works on file:// and at any project subpath. Escape raw-text end tags.
    data = json.dumps(public_data(), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    payload = ('<!-- Public Suffix List, via tldextract, including private suffixes. '
               'Source: https://publicsuffix.org/list/public_suffix_list.dat '
               'License: https://mozilla.org/MPL/2.0/ -->\n'
               '<script type="application/json" id="geo-data">' + data + '</script>\n')
    hashes = []
    for name in ("backend.js", "studio.js", "defense.js"):
        source = asset("static.js" if name == "backend.js" else name)
        if "</script" in source.lower():
            raise ValueError("内联脚本含有结束标记")
        checksum = base64.b64encode(hashlib.sha256(source.encode()).digest()).decode()
        hashes.append(f"'sha256-{checksum}'")
        script = "<script>" + source + "</script>"
        html = html.replace(f'<script src="{name}"></script>',
                            (payload if name == "backend.js" else "") + script)
    if html.count("<script>") != 3 or html.count("<style>") != 2 or 'id="geo-data"' not in html:
        raise ValueError("页面模板已变更，请核对静态导出清单")
    policy = ("default-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; "
              "img-src data:; style-src 'unsafe-inline'; script-src " + " ".join(hashes))
    return html.replace(STAMP, STAMP + '\n  <meta http-equiv="Content-Security-Policy" '
                        f'content="{policy}">')


def export(folder=DEFAULT):
    folder = Path(folder)
    if folder.is_symlink():
        raise ValueError("导出目录不能是符号链接")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "index.html"
    # A CI upload must not include any stale files from the working directory.
    if (any(item != target for item in folder.iterdir()) or target.is_symlink()
            or (target.exists() and STAMP not in target.read_text("utf-8")[:120])):
        raise ValueError("请使用空目录或上次导出的专用目录")
    html = build_html()
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        tmp.write(html.encode("utf-8"))
    Path(tmp.name).replace(target)
    return target


def main():
    parser = argparse.ArgumentParser(description="导出可离线打开的答辩站")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT)
    path = export(parser.parse_args().out_dir)
    print(f"{path}  SHA-256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()

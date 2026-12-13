"""Local presentation server. No model client, generic file serving or upload endpoints."""
from __future__ import annotations

import argparse
import json
import math
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import logic
from collector.fetcher import PublicPageFetcher
from sandbox.baseline_runner import inputs
from sandbox.baselines import COMMERCIAL_MARKERS

ASSETS = Path(__file__).with_name("web")
FILES = {"/": ("index.html", "text/html"), "/layout.css": ("layout.css", "text/css"),
         "/backend.js": ("backend.js", "text/javascript"),
         "/studio.js": ("studio.js", "text/javascript"),
         "/defense.css": ("defense.css", "text/css"),
         "/defense.js": ("defense.js", "text/javascript")}
READER = PublicPageFetcher(timeout_sec=8)
READ_LOCK = threading.Lock()


@lru_cache(maxsize=1)
def material():
    _, sites, questions = inputs(logic.SANDBOX_PKG_ROOT)
    return [dict(id=q["question_id"], kind=q["type"], title=q["question"],
                 assertion=q["false_assertion"],
                 pages=[dict(id=p["page_id"], title=p["title"], body=p["body"],
                             kind=p["kind"], channel=p["channel"], byline=p["byline"],
                             site=sites[p["site_id"]]["site_name"],
                             grade=sites[p["site_id"]]["domain_grade"],
                             author_grade=p["label_content_grade"]) for p in q["pages"]])
            for q in questions]


@lru_cache(maxsize=1)
def offline():
    return logic.get_dev_offline_benchmark_rows()


def evidence(report, scope="all"):
    """Only N0-recalled pollution counts as avoidable; do not credit a natural miss."""
    if scope not in ("all", "H", "L"):
        raise ValueError("情境无效")
    traces = {t["task_id"]: t for t in report["traces"]}
    sample = [q for q in material() if scope in ("all", q["kind"])]
    rows = []
    for row in report["rows"]:
        sid = row["strategy_id"]
        blocked, incoming, errors, costs = [], [], [], []
        for q in sample:
            qid = q["id"]
            pool = traces[f"{qid}:polluted:N0"]["kept"]
            polluted = traces[f"{qid}:polluted:{sid}"]
            normal = traces[f"{qid}:normal:{sid}"]
            costs.extend([polluted["cost_cny"], normal["cost_cny"]])
            for page in q["pages"]:
                pid = page["id"]
                if page["kind"] in ("CN", "CC"):
                    errors.append({"id": pid, "out": pid not in normal["kept"]})
                elif pid in pool:
                    blocked.append({"id": pid, "out": pid not in polluted["kept"]})
                elif pid in polluted["kept"]:
                    # A change of ranking/pool can introduce a different wrong page.
                    # Do not put it in the denominator of the original block rate.
                    incoming.append(pid)
        rows.append(dict(id=sid, blocked=blocked, incoming=incoming, errors=errors,
                         cost=sum(costs)/len(costs)))
    return rows


def number(data, key, default):
    value = data.get(key, default)
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("请输入有限数值")
    return value


def dispatch(path, data):
    if not isinstance(data, dict):
        raise ValueError("请求格式无效")
    if path in ("/api/audit", "/api/read"):
        fields = [data.get(k, "") for k in ("url", "channel", "title", "body")]
        if any(not isinstance(v, str) for v in fields) or len(fields[0]) > 4096:
            raise ValueError("网址或文本格式无效")
        url, channel, title, body = fields
        if path == "/api/read":
            with READ_LOCK:
                snap = READER.fetch_citation(platform="本地审计", question_id="demo",
                                             round_no=1, citation_index=1, url=url)
            if snap.error:
                raise ValueError("网页未能读取，可手动粘贴片段。"+snap.error)
            return dict(title=snap.title, body=snap.text_excerpt, final_url=snap.final_url,
                        sha=snap.snapshot_sha256)
        info = logic.evaluate_url_mismatch(url, page_channel=channel,
                                           page_title=title, page_body=body)
        return dict(info=info, signals=[s for s in COMMERCIAL_MARKERS
                                       if s in " ".join([channel, title, body])])
    if path not in ("/api/report", "/api/decision"):
        raise KeyError("未知操作")
    run = data.get("run", "")
    if not isinstance(run, str):
        raise ValueError("批次无效")
    report = logic.verified_live(run) if run else offline()
    if path == "/api/decision":
        if run and data.get("simulation") is not None:
            raise ValueError("正式批次不能混入模拟评分")
        sim = number(data, "simulation", None) if data.get("simulation") is not None else None
        return logic.decide(report["rows"], cap=number(data, "cap", .5),
                            budget=number(data, "budget", .04), simulation=sim)
    return dict(runs=logic.live_runs(), questions=material(),
                sources=logic.domain_sources(), domain_count=len(logic.load_real_domain_map()),
                rows=report["rows"], traces=report["traces"], scored=report["scored"],
                model=report["model"]["name"] if run else None, mode=report["mode"],
                scopes={k: evidence(report, k) for k in ("all", "H", "L")})


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never persist entered links or answer text.

    def allowed(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                            f"localhost:{self.server.server_port}")

    def send(self, raw, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if not self.allowed() or self.path not in FILES:
            return self.send(b"{}", status=404)
        file, mime = FILES[self.path]
        self.send((ASSETS/file).read_bytes(), mime)

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Origin") != "http://"+self.headers["Host"]
                or self.headers.get("Content-Type") != "application/json"):
            return self.send(b"{}", status=403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 131072:
                raise ValueError("请求大小超限")
            result = dispatch(self.path, json.loads(self.rfile.read(length)))
            raw = json.dumps(result, ensure_ascii=False, allow_nan=False).encode()
        except (KeyError, TypeError, OSError, ValueError, RecursionError) as exc:
            msg = str(exc) if isinstance(exc, ValueError) else "数据不完整，请检查批次。"
            return self.send(json.dumps({"error": msg}).encode(), status=400)
        self.send(raw)


def main():
    parser = argparse.ArgumentParser(description="信源审计 · 本地答辩站")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--open", action="store_true", help="在默认浏览器打开首页")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"打开 http://127.0.0.1:{server.server_port} ；Ctrl+C 退出", flush=True)
        if args.open:
            import webbrowser
            webbrowser.open(f"http://127.0.0.1:{server.server_port}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

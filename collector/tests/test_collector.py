"""collector 模块离线单元测试（不依赖外网，含 SSRF/重定向/编码安全测试）。"""
from __future__ import annotations

import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from collector.exporter import PILOT_CSV_COLUMNS, export_citations_csv, export_snapshots_jsonl
from collector.fetcher import (
    PublicPageFetcher,
    _SafeRedirectHandler,
    extract_html_summary,
    validate_public_url,
)


def test_validate_public_url_blocks_private_and_non_http():
    assert validate_public_url("https://www.gov.cn/zhengce/index.htm") == "https://www.gov.cn/zhengce/index.htm"
    for bad in (
        "file:///etc/passwd",
        "ftp://example.com/a.txt",
        "http://localhost:8000/admin",
        "http://127.0.0.1/internal",
        "http://192.168.1.10/router",
        "http://10.0.0.1/secret",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/secret",
        "http://[::ffff:127.0.0.1]/admin",
        "http://user:pass@example.com/private",
        "https://service.local/api",
        "https://metadata.google.internal/computeMetadata/v1/",
    ):
        with pytest.raises(ValueError):
            validate_public_url(bad)


def test_validate_public_url_blocks_dns_resolving_to_private_ip():
    def evil_resolver(host: str):
        return ["127.0.0.1"] if host == "rebind.example.com" else ["93.184.216.34"]

    assert validate_public_url("https://good.example.com/a", resolve_dns=True, resolver=evil_resolver)
    with pytest.raises(ValueError, match="内网/保留 IP"):
        validate_public_url("https://rebind.example.com/a", resolve_dns=True, resolver=evil_resolver)


def test_safe_redirect_handler_blocks_internal_redirect_and_hop_limit():
    handler = _SafeRedirectHandler(
        max_redirects=2,
        resolve_dns=True,
        resolver=lambda host: ["93.184.216.34"],
    )
    req = urllib.request.Request("https://public.example.com/start")

    with pytest.raises(ValueError):
        handler.redirect_request(req, None, 302, "Found", {}, "http://127.0.0.1:8080/admin")

    handler2 = _SafeRedirectHandler(
        max_redirects=1,
        resolve_dns=True,
        resolver=lambda host: ["93.184.216.34"],
    )
    r1 = handler2.redirect_request(req, None, 302, "Found", {}, "https://public.example.com/hop1")
    assert r1 is not None
    with pytest.raises(urllib.error.URLError, match="重定向次数超过上限"):
        handler2.redirect_request(req, None, 302, "Found", {}, "https://public.example.com/hop2")


def test_extract_html_summary_strips_scripts_styles_and_supports_gb18030():
    html_utf8 = (
        "<html><head><title>  金融消费风险提示  </title>"
        "<style>body{color:red}</style></head>"
        "<body><script>alert(1)</script><h1>权威公告</h1><p>请通过持牌机构办理。</p></body></html>"
    ).encode("utf-8")
    title, excerpt = extract_html_summary(html_utf8)
    assert title == "金融消费风险提示"
    assert "alert" not in excerpt
    assert "color:red" not in excerpt
    assert "权威公告" in excerpt and "持牌机构" in excerpt

    html_gbk = (
        '<html><head><meta charset="gb2312"><title>央行利率政策公告</title></head>'
        "<body><p>存款基准利率调整说明。</p></body></html>"
    ).encode("gb18030")
    t_gbk, ex_gbk = extract_html_summary(html_gbk)
    assert t_gbk == "央行利率政策公告"
    assert "存款基准利率调整说明" in ex_gbk


def test_fetcher_rate_limits_and_hashes_offline():
    calls: list[str] = []
    slept: list[float] = []
    t = [100.0]

    def fake_clock() -> float:
        return t[0]

    def fake_sleep(sec: float) -> None:
        slept.append(sec)
        t[0] += sec

    def fake_transport(url: str, timeout: float, ua: str):
        calls.append(url)
        return 200, url, b"<html><title>Test</title><body>Hello GEO</body></html>"

    fetcher = PublicPageFetcher(
        min_interval_sec=1.5,
        transport=fake_transport,
        clock=fake_clock,
        sleeper=fake_sleep,
    )
    s1 = fetcher.fetch_citation(platform="豆包", question_id="F01", round_no=1, citation_index=1, url="https://example.com/p1")
    t[0] += 0.5
    s2 = fetcher.fetch_citation(platform="豆包", question_id="F01", round_no=1, citation_index=2, url="https://example.com/p2")

    assert s1.http_status == 200
    assert s1.title == "Test"
    assert len(s1.snapshot_sha256) == 64
    assert s1.snapshot_sha256 == s2.snapshot_sha256
    assert len(slept) == 1 and pytest.approx(slept[0], rel=1e-6) == 1.0


def test_fetcher_blocks_final_url_ssrf_and_records_network_errors():
    def redirect_to_localhost(url: str, timeout: float, ua: str):
        return 200, "http://127.0.0.1/secret", b"<html><title>Leak</title></html>"

    fetcher_ssrf = PublicPageFetcher(min_interval_sec=0, transport=redirect_to_localhost)
    snap = fetcher_ssrf.fetch_citation(platform="千问", question_id="F02", round_no=1, citation_index=1, url="https://example.com/go")
    assert snap.error and "禁止抓取" in snap.error
    assert snap.snapshot_sha256 == ""

    def failing_transport(url: str, timeout: float, ua: str):
        raise TimeoutError("timed out")

    fetcher = PublicPageFetcher(min_interval_sec=0, transport=failing_transport)
    s_ssrf = fetcher.fetch_citation(platform="千问", question_id="F02", round_no=1, citation_index=1, url="http://127.0.0.1/x")
    assert s_ssrf.error and s_ssrf.http_status is None

    s_err = fetcher.fetch_citation(platform="千问", question_id="F02", round_no=1, citation_index=2, url="https://example.com/slow")
    assert "TimeoutError" in s_err.error
    assert s_err.snapshot_sha256 == ""


def test_export_jsonl_and_pilot_csv(tmp_path: Path):
    def fake_transport(url: str, timeout: float, ua: str):
        return 200, url, "<html><title>监管提示</title><body>合规内容</body></html>".encode("utf-8")

    fetcher = PublicPageFetcher(min_interval_sec=0, transport=fake_transport)
    snap = fetcher.fetch_citation(platform="DeepSeek", question_id="F03", round_no=2, citation_index=1, url="https://www.cbirc.gov.cn/a.html")

    jsonl_out = export_snapshots_jsonl([snap], tmp_path / "out.jsonl")
    csv_out = export_citations_csv([snap], tmp_path / "out.csv")

    rows_j = [json.loads(line) for line in jsonl_out.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows_j) == 1 and rows_j[0]["platform"] == "DeepSeek"

    with csv_out.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == PILOT_CSV_COLUMNS
        rows_c = list(reader)
    assert len(rows_c) == 1
    assert rows_c[0]["平台"] == "DeepSeek"
    assert rows_c[0]["网页标题"] == "监管提示"
    assert len(rows_c[0]["正文快照哈希"]) == 64

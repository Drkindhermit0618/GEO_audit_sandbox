"""collector 模块离线单元测试（不依赖外网）。"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from collector.exporter import PILOT_CSV_COLUMNS, export_citations_csv, export_snapshots_jsonl
from collector.fetcher import PublicPageFetcher, extract_html_summary, validate_public_url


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
        "https://service.local/api",
    ):
        with pytest.raises(ValueError):
            validate_public_url(bad)


def test_extract_html_summary_strips_scripts_and_styles():
    html = (
        "<html><head><title>  金融消费风险提示  </title>"
        "<style>body{color:red}</style></head>"
        "<body><script>alert(1)</script><h1>权威公告</h1><p>请通过持牌机构办理。</p></body></html>"
    ).encode("utf-8")
    title, excerpt = extract_html_summary(html)
    assert title == "金融消费风险提示"
    assert "alert" not in excerpt
    assert "color:red" not in excerpt
    assert "权威公告" in excerpt and "持牌机构" in excerpt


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


def test_fetcher_records_ssrf_and_network_errors_without_crashing():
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

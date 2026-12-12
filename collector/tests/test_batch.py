import hashlib
import json

import pytest
from openpyxl import load_workbook

from analysis.pilot import inbox, pipeline
from collector import batch, fetcher
from collector.fetcher import PublicPageFetcher

URL = "https://www.cctv.com/finance"
ROW = dict(round_label="R1", member="A", platform="腾讯元宝", account_id="YB01",
           question_id="F-K01", answer_text="=1+2", citations=[{"url": URL}])


def source(tmp_path, *rows):
    p = tmp_path / "input.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return p


def test_excel_to_inbox_to_real_merge(tmp_path):
    path = batch.template(tmp_path / "采集.xlsx")
    wb = load_workbook(path)
    wb["采集"].append(["R1", "A", "腾讯元宝", "网页", "YB01", "F-K01", "回答", URL+"\n"+URL])
    wb["采集"].append(["R2", "B", "豆包", "App", "DB01", "F-K02", "无引用"])
    wb.save(path)
    out, data = tmp_path / "batch", tmp_path / "data"
    raw = b"<title>=cmd()</title>"
    f = PublicPageFetcher(transport=lambda url, *_: (200, url, raw))
    s = batch.collect(path, out, fetcher=f)
    assert (s["requests"], s["duplicate_citations"], s["answers"]) == (1, 1, 2)
    assert s["coverage"]["元宝/R1"] == 1
    sheet = load_workbook(out / "记录.xlsx", data_only=True)["引用记录"]
    assert sheet["D2"].value == "=cmd()" and sheet["J2"].value == "A"
    assert hashlib.sha256(raw).hexdigest() in sheet["K2"].value
    inbox.sort_inbox(out, data, data / "out", tmp_path / "sandbox")
    merged = pipeline.merge(data, data / "out")
    assert merged["answers"] == merged["citations"] == 2


def test_retry_resume_and_per_round_snapshots(tmp_path):
    calls = []
    def transport(url, *_):
        calls.append(url)
        if len(calls) == 1:
            return 503, url, b"error"
        if len(calls) == 3:
            raise KeyboardInterrupt
        return 200, url, b"ok"

    f = PublicPageFetcher(transport=transport, min_interval_sec=0)
    path = source(tmp_path, ROW, ROW, dict(ROW, round_label="R2"))
    out = tmp_path / "out"
    with pytest.raises(KeyboardInterrupt):
        batch.collect(path, out, fetcher=f, sleep=lambda _: None)
    assert not (out / "记录.xlsx").exists()
    s = batch.collect(path, out, fetcher=f)
    assert s["duplicate_answers"] == 1 and s["resumed"] == 1 and s["requests"] == 1
    assert len(calls) == 4
    assert load_workbook(out/"记录.xlsx", data_only=True)["回答记录"]["N2"].value == "=1+2"


def test_failed_entries_visible_and_retried_next_run(tmp_path):
    out, path = tmp_path / "out", source(tmp_path, ROW)
    fail = PublicPageFetcher(transport=lambda url, *_: (404, url, b"err"))
    assert batch.collect(path, out, fetcher=fail)["failed"] == 1
    assert not json.loads((out/"快照.jsonl").read_text("utf8"))["snapshot_sha256"]
    ok = PublicPageFetcher(transport=lambda url, *_: (200, url, b"ok"))
    assert batch.collect(path, out, fetcher=ok)["failed"] == 0


@pytest.mark.parametrize("change", [{"platform": "未知"}, {"round_label": "R3"},
    {"question_id": "X"}, {"answer_text": "字"*32768}, {"citations": [{}]},
    {"citations": [{"url": "https://100.64.0.1"}]}, {"answer_text": "有冲突"}])
def test_fail_before_network(tmp_path, change):
    with pytest.raises(ValueError):
        batch.collect(source(tmp_path, ROW, dict(ROW, **change)), tmp_path / "out", fetcher=object())


def test_http_charset_and_redirect_revalidation(monkeypatch):
    from email.message import Message
    from contextlib import nullcontext
    from types import SimpleNamespace
    raw = "<title>é</title>".encode("latin-1")
    headers = Message()
    headers["Content-Type"] = "text/html; charset=iso-8859-1"
    reply = SimpleNamespace(status=200, headers=headers, length=len(raw), read=lambda n: raw,
                            getheader=lambda k: "https://127.0.0.1/")
    ips = []
    class Stub:
        def __init__(self, host, port, ip, tls, timeout):
            ips.append(ip)
        def request(self, *args, **kwargs): pass
        def getresponse(self): return nullcontext(reply)
        def close(self): pass
    monkeypatch.setattr(fetcher, "_PinnedConnection", Stub)
    f = PublicPageFetcher(resolver=lambda host: ["93.184.216.34"], min_interval_sec=0)
    args = dict(platform="豆包", question_id="F-K01", round_no=1, citation_index=1, url=URL)
    assert f.fetch_citation(**args).title == "é"
    reply.status = 302
    assert f.fetch_citation(**args).error
    assert ips == ["93.184.216.34"]*2
    reply.status, reply.length = 200, fetcher.MAX_RESPONSE_BYTES + 1
    assert not f.fetch_citation(**args).snapshot_sha256


def test_coverage_counts_distinct_paired_questions_not_number_of_rows():
    from dataclasses import replace
    from collector.bridge import parse_record
    example = parse_record(ROW)
    all_rows = [replace(example, platform=p, round_label=r, question_id=f"F-K{i:03}")
                for p in batch.config.PLATFORMS for r in ("R1", "R2") for i in range(1, 241)]
    assert len(all_rows) == 1920 and batch.coverage(all_rows)["matched_240"]
    all_rows[0] = replace(all_rows[1], member="B")
    stats = batch.coverage(all_rows)
    assert not stats["matched_240"] and stats["coverage"]["豆包/R1"] == 240
    assert stats["repeated_observations"]["豆包/R1"] == 1
    assert stats["missing_from_union"]["豆包/R1"] == ["F-K001"]

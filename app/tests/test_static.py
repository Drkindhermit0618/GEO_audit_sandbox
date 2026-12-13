"""Public build: offline-only, repeatable, and agrees with the Python endpoints."""
import base64
import hashlib
import json
import re
import shutil
import subprocess

import pytest

from app import export_static as pages, studio


def test_single_file_rebuild_offline_and_no_batch_names(monkeypatch, tmp_path):
    def private(*a, **k):
        pytest.fail("do not inspect local batches or read URLs")

    monkeypatch.setattr(studio.logic, "live_runs", private)
    monkeypatch.setattr(studio.logic, "verified_live", private)
    monkeypatch.setattr(studio.READER, "fetch_citation", private)
    monkeypatch.setenv("OPENAI_API_KEY", "never-copy-this-value")
    page = pages.export(tmp_path)
    data = page.read_bytes()
    assert list(tmp_path.iterdir()) == [page]
    assert pages.export(tmp_path).read_bytes() == data
    html = data.decode()
    for forbidden in ('<script src=', 'href="/', '/api/', 'fetch(', 'never-copy-this-value'):
        assert forbidden not in html
    assert "connect-src 'none'" in html
    code = re.findall(r"<script>(.*?)</script>", html, re.S)
    assert len(code) == 3
    for script in code:
        sha = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        assert f"'sha256-{sha}'" in html
    payload = json.loads(html.split('id="geo-data">')[1].split('</script>')[0])
    assert payload["report"]["runs"] == []
    assert len(payload["rules"]["grades"]) == 218
    assert payload["report"]["scopes"] == {
        key: studio.evidence(studio.offline(), key) for key in ("all", "H", "L")}


def test_public_export_rejects_scored_or_paid(monkeypatch):
    dry = studio.offline()
    for suspect in (dict(dry, scored=True), dict(dry, split="test"),
                    dict(dry, traces=[dict(t, calls=1) for t in dry["traces"]])):
        monkeypatch.setattr(studio, "offline", lambda: suspect)
        with pytest.raises(ValueError, match="离线开发集"):
            pages.public_data()


def test_do_not_overwrite_or_package_foreign_files(tmp_path):
    page = tmp_path/"index.html"
    page.write_text("original", encoding="utf-8")
    with pytest.raises(ValueError):
        pages.export(tmp_path)
    assert page.read_text() == "original"
    page.write_text(pages.STAMP, encoding="utf-8")
    (tmp_path/"private.csv").write_text("unrelated", encoding="utf-8")
    with pytest.raises(ValueError):
        pages.export(tmp_path)


def test_escaped_embedded_data(monkeypatch):
    value = "</script><script>throw 42</script>"
    monkeypatch.setattr(pages, "public_data", lambda: {"title": value})
    html = pages.build_html()
    assert value not in html
    assert json.loads(html.split('id="geo-data">')[1].split('</script>')[0])["title"] == value


@pytest.mark.skipif(not shutil.which("node"), reason="Node required for JS parity test")
def test_static_decisions_and_url_rules_match_python():
    data = pages.public_data()
    urls = [f"https://{h}/news/" for h in data["rules"]["grades"]]
    urls.extend(["https://news.nfra.gov.cn/report?a=4&utm_source=test#test",
                 "https://mp.weixin.qq.com/s?__biz=3&mid=2&a=removed",
                 "https://www.sohu.com/a/123", "https://abc.github.io/path",
                 "https://unknown.example/", "https://sub.foo.co.uk/a/#/item",
                 "https://page.sm.cn/x?h=www.bilibili.com&id=21&q=abc",
                 "https://page.sm.cn/x?h=bad&h=invalid"])
    checks = [["audit", {"url": url, "channel": "商讯" if i % 2 else "政策公告"}]
              for i, url in enumerate(urls)]
    checks += [["decision", {"budget": b, "cap": c, "simulation": s}]
               for b in (0, .008, .024, .028, .04)
               for c in (0, .1, .25, .5, .75, 1) for s in (None, .05, .1, .11)]
    js = """
const input=JSON.parse(require("fs").readFileSync(0,"utf8"));
const document={getElementById:()=>({textContent:JSON.stringify(input.data)})};
""" + (studio.ASSETS/"static.js").read_text("utf8") + """
Promise.all(input.checks.map(args=>api(...args))).then(rows=>console.log(JSON.stringify(rows)));
"""
    actual = json.loads(subprocess.run(
        ["node", "-e", js], input=json.dumps(dict(data=data, checks=checks)).encode(),
        stdout=subprocess.PIPE, check=True, timeout=30).stdout)
    assert len(actual) == len(checks)
    for (op, args), result in zip(checks, actual):
        expected = studio.dispatch("/api/"+op, args)
        if op == "audit":
            assert result == expected, args
        else:
            assert result == [{k: row[k] for k in got}
                              for got, row in zip(result, expected)], args
            assert len(result) == len(expected)

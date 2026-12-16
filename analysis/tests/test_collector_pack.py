import csv

import pytest
from openpyxl import load_workbook

from analysis import capture_qc as qc
from analysis import collector_pack as pack


@pytest.fixture
def task(tmp_path):
    bank = tmp_path / "bank.csv"
    bank.write_text("question_id,scene\nF-K01,金融理财\n", encoding="utf8")
    folder = tmp_path / "tasks"
    assert pack.main(["split", "--bank", str(bank), "--out", str(folder)]) == 0
    assert {p.stem for p in folder.glob("*.csv")} == {
        f"{p}_{t}" for p in pack.PLAT for t in ("T1", "T2")}
    assert len(list(folder.glob("*.xlsx"))) == 8
    path = folder / "腾讯元宝_T1.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        header, row = csv.reader(f)
    row[5:11] = ["A", "a01", "网页", "模拟", '甲,"乙"\n丙', "https://example.org\n" * 2]
    (tmp_path / row[-1]).write_bytes(b"mock")
    return bank, path, header, row


def save(path, header, row):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([header, row])


def test_mixed_qc(task, tmp_path):
    bank, path, header, row = task
    save(path, header, row)
    second = path.with_name("千问_T2.xlsx")
    book = load_workbook(second)
    sheet = book["采集"]
    assert len(sheet.data_validations.dataValidation) == 3
    for i, value in enumerate(["B", "b02", "App", "模拟", "无引用"], 6):
        sheet.cell(2, i, value)
    (tmp_path / sheet["L2"].value).write_bytes(b"mock")
    book.save(second)
    out = tmp_path / "ok"
    assert pack.main(["merge", "--bank", str(bank), "--shots", str(tmp_path), "--out",
                      str(out), str(path), str(second), str(path)]) == 0
    answers, snaps = out / "answers.jsonl", out / "snapshots.jsonl"
    assert [s["citation_index"] for s in qc.read_rows(snaps)] == [1, 2]
    batch = qc.capture(bank, answers, snaps)
    assert batch["asks"] == batch["raw"] == 2
    assert batch["cells"]["元宝/R1"]["done"] == batch["cells"]["千问/R2"]["done"] == 1
    assert len(batch["refs"]) == 1 and not batch["refs"][0]["usable"]
    assert qc.report(batch, .05, .15, .5)["missing"] == 6


@pytest.mark.parametrize("column,value,reason", [
    (0, "其他", "平台"), (1, "R1", "窗口"), (2, "F-R99", "题号"),
    (5, "", "成员"), (6, "", "账号"), (7, "手机", "界面"), (8, "", "模型"),
    (9, " ", "回答"), (10, "ftp://example.org", "网址"), (10, "http://127.0.0.1", "网址"),
    (11, "", "截图"), (None, "", "列数"), (9, "另一个版本", "冲突"),
])
def test_bad_submission(task, tmp_path, column, value, reason):
    bank, path, header, row = task
    save(path, header, row)
    other = tmp_path / "other.csv"
    if column is None:
        row.pop()
    else:
        row[column] = value
    save(other, header, row)
    assert pack.merge(pack.plan(bank), [path, other], tmp_path, tmp_path) == 1
    error = (tmp_path / "errors.md").read_text(encoding="utf8")
    assert reason in error and "other.csv 第 2 行" in error
    assert not list(tmp_path.glob("*.jsonl"))


def test_missing_image_and_header(task, tmp_path):
    bank, path, header, row = task
    save(path, header, row)
    other = tmp_path / "other.csv"
    save(other, header[:-1], row)
    assert pack.merge(pack.plan(bank), [path, other], path.parent, tmp_path) == 1
    error = (tmp_path / "errors.md").read_text(encoding="utf8")
    assert "截图" in error and "表头" in error


@pytest.fixture
def merged(task, tmp_path):
    bank, path, header, row = task
    row[10] += "https://example.net"
    save(path, header, row)
    assert pack.merge(pack.plan(bank), [path], tmp_path, tmp_path) == 0
    return bank, tmp_path / "snapshots.jsonl", ["fetch-snapshots", "--run", str(tmp_path)]


def test_fetch_resume_qc(merged, monkeypatch):
    bank, path, cmd = merged
    calls = []

    def transport(url, timeout, agent):
        calls.append(url)
        if len(calls) == 1:
            raise TimeoutError()
        return 200, url, b"<p>synthetic evidence</p>"

    def factory(min_interval_sec):
        assert min_interval_sec == 2
        return original(transport=transport, min_interval_sec=min_interval_sec)

    original = pack.PublicPageFetcher
    monkeypatch.setattr(pack, "PublicPageFetcher", factory)
    before = path.read_bytes()
    assert pack.main(cmd + ["--dry-run"]) == 0
    assert not calls and path.read_bytes() == before
    cmd += ["--interval", "2"]
    assert pack.main(cmd) == 0
    a, b, c = qc.read_rows(path)
    assert len(calls) == 2 and "TimeoutError" in a["error"] == b["error"]
    assert c["http_status"] == 200 and c["text_excerpt"] == "synthetic evidence"
    assert pack.main(cmd) == pack.main(cmd) == 0
    assert calls == [a["url"], c["url"], a["url"]]
    x, y, z = qc.read_rows(path)
    assert x["snapshot_sha256"] == y["snapshot_sha256"] and z == c
    batch = qc.capture(bank, path.with_name("answers.jsonl"), path)
    assert batch["raw"] == 3 and len(batch["refs"]) == 2
    assert all(r["usable"] for r in batch["refs"])


def test_fetch_preflight(merged, monkeypatch):
    _, path, cmd = merged
    monkeypatch.setattr(pack, "PublicPageFetcher", lambda **kw: pytest.fail("network"))
    with pytest.raises(SystemExit):
        pack.main(cmd + ["--interval", "0"])
    path.write_text(path.read_text(encoding="utf8").replace("example.net", "example.com"),
                    encoding="utf8")
    with pytest.raises(ValueError, match="不符"):
        pack.main(cmd)

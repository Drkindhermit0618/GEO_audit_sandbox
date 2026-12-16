import pytest

from analysis import domain_review as review


@pytest.fixture
def packs(monkeypatch, tmp_path):
    monkeypatch.setattr(review, "LOCAL", tmp_path)
    monkeypatch.setattr(review, "SOURCE", tmp_path / "source.csv")
    monkeypatch.setattr(review, "MASTER", tmp_path / "master.csv")
    rows = [[f"d{i}.example", "模拟", "C", "来源", "", "未在线核实"] for i in range(106)]
    master = [dict(zip(review.HEADER, row)) for row in rows]
    source = [dict(zip(review.FIELDS, [f"{i % 3 + 1} 核查", *row[:3], row[5], row[3]]))
              for i, row in enumerate(rows)]
    review.SOURCE.write_text(review.csv_text(source, review.FIELDS), "utf8")
    review.MASTER.write_text(review.csv_text(master, review.HEADER), "utf8")
    (tmp_path / "suggestions.csv").write_text("主域名,预筛建议\nd0.example,建议复查\n", "utf8")
    review.export(with_ai=True)
    for p in "123":
        path = tmp_path / f"priority-{p}.csv"
        pack = review.read(path, review.PACK)
        assert all(r["status"] == "ai_draft" and not r["人工等级"] for r in pack.values())
        if p == "1":
            assert pack["d0.example"]["预筛建议"] == "建议复查"
        for r in pack.values():
            r.update(status="human_reviewed", 人工等级="账号类", 复核人="甲",
                     证据链接="https://proof.example/item")
        path.write_text(review.csv_text(pack.values(), review.PACK), "utf8")
    return tmp_path / "priority-1.csv"


@pytest.mark.parametrize("edit", [
    {"status": "ai_draft"}, {"复核人": ""}, {"复核人": "AI"}, {"人工等级": "待定"},
    {"域名级等级": "A"}, {"证据链接": ""}, {"证据链接": "file:///a"},
    {"证据链接": "https://a..com"}, {"证据链接": "https://a.example:bad"},
    {"证据链接": "https://a.example b"}, {"主域名": "other.example"},
    {"主域名": "d3.example"}, None,
])
def test_reject(packs, edit):
    rows = list(review.read(packs, review.PACK).values())
    if edit:
        rows[0].update(edit)
    else:
        rows.pop()
    packs.write_text(review.csv_text(rows, review.PACK), "utf8")
    with pytest.raises(ValueError):
        review.check()
    assert not (review.LOCAL / "pending").exists()


def test_merge_copy_only(packs):
    old = review.MASTER.read_bytes()
    rows = list(review.read(packs, review.PACK).values())
    for row, grade in zip(rows, "ABCDU"):
        row["人工等级"] = grade
    packs.write_text(review.csv_text(rows, review.PACK), "utf8")
    review.check()
    assert review.MASTER.read_bytes() == old
    out = review.LOCAL / "pending"
    draft = review.read(out / "domain_map.draft.csv", review.HEADER)
    assert len(draft) == 106
    assert draft["d1.example"]["域名级等级"] == "按账号判断"
    assert draft["d12.example"]["域名级等级"] == "U"
    assert "+d0.example" in (out / "domain_map.diff").read_text("utf8")
    with pytest.raises(FileExistsError):
        review.export()

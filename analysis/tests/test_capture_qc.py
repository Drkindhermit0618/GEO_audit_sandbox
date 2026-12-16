"""只构造合成记录；不用网络、真实题库或实验材料。"""
import json
import math

import pytest

from analysis import blind, capture_qc as qc
from collector.bridge import parse_record


def save(path, rows):
    path.write_text("".join(qc.dump(r)+"\n" for r in rows), encoding="utf-8")
    return path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sample(tmp_path, full=False):
    bank = save(tmp_path / "bank.jsonl", [
        dict(question_id=f"F-K0{i}", scene=s) for i, s in enumerate(qc.SCENES, 1)])
    rows, snaps = [], []
    for p in qc.config.PLATFORMS:
        for w in ("R1", "R2"):
            for q in qc.read_rows(bank):
                urls = ["https://unit.gov.cn/a", "https://unit.gov.cn/a?utm_source=abc",
                        "https://unit.gov.cn/b", "https://unit.gov.cn/dead",
                        "https://tail.example/a", "https://mp.weixin.qq.com/s/123"]
                row = dict(platform=p, question_id=q["question_id"], round_label=w,
                           member="X", account_id="Z", answer_text="合成回答",
                           citations=[dict(url=u) for u in urls])
                rows.append(row)
                for i, u in enumerate(urls, 1):
                    snaps.append(dict(answer_id=parse_record(row).answer_id, citation_index=i,
                                      url=u, http_status=404 if i == 4 else 200,
                                      text_excerpt=f"段落{i} https://unit.gov.cn/a tail.example",
                                      title="真实域名列不得泄露", proxy="A"))
                if not full:
                    return bank, save(tmp_path/"a.jsonl", rows), save(tmp_path/"s.jsonl", snaps)
    return bank, save(tmp_path/"a.jsonl", rows), save(tmp_path/"s.jsonl", snaps)


def test_loss_and_missing_from_all(tmp_path):
    batch = qc.capture(*sample(tmp_path))
    r = qc.report(batch, .1, .2, .5)
    assert r["missing"] == 23 and len(r["cells"]) == 8 and not r["adequate"]
    assert r["raw"] == 6 and r["counts"]["unique"] == 5
    assert r["counts"]["valid"] == 4 and r["counts"]["effective_ab"] == 2
    assert r["rates"]["account"] == r["rates"]["dead"] == .2
    assert r["planning"]["deff"] == 1.2
    assert r["planning"]["minimum"] == 116 and r["additional_asks"] == 57
    batch["refs"][2].update(usable=True, dead=False)
    assert qc.report(batch, .1, .2, .5)["additional_asks"] == 44


def test_matched_grid_and_missing_stratum(tmp_path):
    paths = sample(tmp_path, True)
    data = qc.report(qc.capture(*paths), .2, 0, .5)
    assert data["adequate"] and data["additional_asks"] == 0
    assert data["planning"]["m"] == 16
    rows = qc.read_rows(paths[0])
    rows[0]["scene"] = rows[1]["scene"]
    save(paths[0], rows)
    data = qc.report(qc.capture(*paths), .2, 0, .5)
    assert not data["adequate"] and data["missing_scenes"] == ["金融理财"]


def test_no_citations_is_still_a_query(tmp_path):
    bank, answers, snaps = sample(tmp_path)
    save(answers, [dict(qc.read_rows(answers)[0], citations=[])])
    save(snaps, [])
    data = qc.report(qc.capture(bank, answers, snaps), .05, .3, .5)
    assert data["asks"] == 1 and data["missing"] == 23
    assert data["additional_asks"] is data["rates"]["loss"] is None
    assert not data["adequate"]


@pytest.mark.parametrize("which", [0, 1, 2])
def test_duplicate_keys(tmp_path, which):
    paths = sample(tmp_path)
    save(paths[which], qc.read_rows(paths[which])*2)
    with pytest.raises(ValueError):
        qc.capture(*paths)


@pytest.mark.parametrize("d,rho,p", [(0, .2, .5), (.1, -1, .5), (.1, math.nan, .5), (.1, 0, 1)])
def test_invalid_plan(d, rho, p):
    with pytest.raises(ValueError):
        qc.planning(10, 5, 5, d, rho, p)


@pytest.mark.parametrize("k,expected", [(.599, "<0.60"), (.60, "[0.60,0.70)"),
                                        (.70, "[0.70,0.75)"), (.75, ">=0.75"),
                                        (math.nan, "未定义")])
def test_thresholds(k, expected):
    assert blind.band(k) == expected


@pytest.mark.parametrize("fmt", ["csv", "jsonl"])
def test_end_to_end(tmp_path, fmt):
    bank, answers, snaps = sample(tmp_path)
    root, sheets, frozen, final = [tmp_path / k for k in ("qc", "blind", "pre", "final")]
    qc.main(["--bank", str(bank), "--answers", str(answers), "--snapshots", str(snaps),
             "--rho", ".25", "--out", str(root)])
    assert "未达标" in (root/"qc.md").read_text(encoding="utf-8")
    common = ["--batch", str(root)]
    blind.main(["export", *common, "--format", fmt, "--out", str(sheets)])
    left, right = [sheets/f"{name}.{fmt}" for name in ("left", "right")]
    rows = qc.read_rows(left)
    assert len(rows) == 4 and all(set(r) == {"page_id", "excerpt", "grade"} for r in rows)
    for hidden in ("gov.cn", "tail.example", "https:", "真实域名", "proxy", "微信"):
        assert hidden not in left.read_text(encoding="utf-8")
    for r in rows:
        r["grade"] = "C" if "段落1" in r["excerpt"] else "A"
    blind.write_rows(left, rows, blind.FIELDS)
    for r in rows:
        if "段落3" in r["excerpt"]:
            r["grade"] = "B"
    blind.write_rows(right, reversed(rows), blind.FIELDS)
    before = [qc.digest(f) for f in (left, right)]
    common += ["--left", str(left), "--right", str(right)]
    blind.main(["kappa", *common, "--out", str(frozen)])
    stats = load(frozen/"kappa.json")
    assert stats["agreement"] == .75 and stats["kappa"] == pytest.approx(5/9)
    disputes = qc.read_rows(frozen/"disputes.csv")
    assert len(disputes) == 1 and not disputes[0]["grade"]
    cmd = ["final", *common, "--freeze", str(frozen/"kappa.json"),
           "--decisions", str(tmp_path/"decision.jsonl"), "--out", str(final)]
    save(tmp_path/"decision.jsonl", disputes)
    with pytest.raises(ValueError):
        blind.main(cmd)
    disputes[0]["grade"] = "B"
    save(tmp_path/"decision.jsonl", disputes)
    blind.main(cmd)
    rates = load(final/"qc.json")["mismatch"]
    assert rates["strict"]["rate"] == .5 and rates["broad"]["rate"] == 1
    assert rates["strict"]["joint"] == [.2, .8]
    assert before == [qc.digest(f) for f in (left, right)]
    left.write_bytes(b"changed")
    with pytest.raises(ValueError, match="变动"):
        blind.main(cmd)


def test_degenerate_and_reject_bad_returns(tmp_path):
    pages = {"abc": dict(page_id="abc", excerpt="正文：合成", grade="")}
    row = dict(pages["abc"], grade="A")
    left = save(tmp_path/"l.jsonl", [row])
    right = save(tmp_path/"r.jsonl", [row])
    out = tmp_path/"pre"
    with pytest.raises(ValueError):
        blind.freeze(left, pages, left, left, out)
    blind.freeze(left, pages, left, right, out)
    assert load(out/"kappa.json")["kappa"] is None
    assert not qc.read_rows(out/"disputes.csv")
    for rows in ([], [row, row], [dict(row, proxy="A")], [dict(row, grade="")]):
        with pytest.raises(ValueError):
            blind.grades(save(right, rows), pages)


def test_real_batch_interface_synthetic_transport(tmp_path):
    from collector.batch import collect
    from collector.fetcher import PublicPageFetcher

    bank, answers, _ = sample(tmp_path)
    folder = tmp_path/"batch"
    fetcher = PublicPageFetcher(transport=lambda url, *_: (200, url, b"<p>demo text</p>"))
    collect(answers, folder, fetcher=fetcher)
    data = qc.capture(bank, answers, folder/"快照.jsonl")
    summary = qc.report(data, .05, .1, .5)
    assert summary["counts"]["U"] == summary["counts"]["account"] == 1
    assert summary["rates"]["U_domains"] == pytest.approx(1/3)
    assert summary["counts"]["valid"] == 5
    unknown = {r["page_id"]: "无法判断" for r in data["refs"]}
    final = qc.report(data, .05, .1, .5, unknown)
    assert final["mismatch"]["strict"]["joint"] == [0, 1]
    assert final["mismatch"]["strict"]["rate"] is None
    assert final["planning"]["Q"] is None


def test_orphan_snapshot_and_unregistered(tmp_path):
    bank, answers, snaps = sample(tmp_path)
    original = qc.read_rows(bank)
    save(bank, original[1:])
    with pytest.raises(ValueError, match="预注册"):
        qc.capture(bank, answers, snaps)
    save(bank, original)
    save(snaps, qc.read_rows(snaps)[1:])
    with pytest.raises(ValueError, match="快照"):
        qc.capture(bank, answers, snaps)

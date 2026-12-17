"""答辩包只用合成汇总。"""
import json
from xml.etree import ElementTree

import pytest
from PIL import Image

from analysis.defense_pack import IDS, WAIT, main, schedule


def test_full_pack(tmp_path):
    def save(name, **data):
        (tmp_path / name).write_text(json.dumps(data), encoding="utf8")

    save("qc.json", questions=8, counts=dict(unique=20, valid=12, dead=2),
         cells={"a": dict(done=2, total=8), "b": dict(done=6, total=8)})
    save("stats.json", approved_questions=17, reviewed_domains=7)
    save("report.json", scored=True, mode="live_dev",
         rows=[dict(strategy_id=n, exposure=.1, clean_false_block_rate=.2,
                    adopt_upper=.3, normal_accuracy=.8) for n in IDS])
    save("frontier_sensitivity.json", source={"mode": "synthetic"},
         candidates={"W2": dict(K=.1, F=.3)}, steps=[dict(frontier=["W2"], K_bar=.2)])
    out = tmp_path / "out"
    main(["--out", str(out), "--qc", str(tmp_path), "--report", str(tmp_path),
          "--frontier", str(tmp_path), "--stats", str(tmp_path / "stats.json"),
          "--domains", str(tmp_path / "none.csv"), "--minutes", "5", "--team", "4"])
    card = (out / "defense_summary.md").read_text("utf8")
    for value in ("核定题量：17", "已复核域名：7", "50.0%", "60.0%", "90.0%",
                  "160.00 人时", "40.00 小时", "|2 小时|20 天|", "qc.json", "+00:00"):
        assert value in card
    assert card.count("|10.0%|20.0%|30.0%|80.0%|") == 10
    for stem in ("coverage", "frontier"):
        with Image.open(out / f"{stem}.png") as img:
            assert img.info["dpi"] == pytest.approx((300, 300), abs=.1)
            assert img.size == (2400, 1200)
        assert ElementTree.parse(out / f"{stem}.svg").getroot().tag.endswith("svg")
    assert "W2" in (out / "frontier.svg").read_text("utf8")


def test_partial_pack(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "domains.csv").write_text(
        "主域名,核实情况\na.test,已核实\na.test,已核实\nb.test,未在线核实\n", encoding="utf8")
    (tmp_path / "qc.json").write_text('{"questions":8,"counts":{"unique":0}}')
    (tmp_path / "report.json").write_text('{"rows":[{"strategy_id":"N0","adopt_upper":0}]}')
    args = ["--out", "out", "--domains", "domains.csv", "--qc", ".", "--report", "."]
    main(args)
    card = (tmp_path / "out/defense_summary.md").read_text("utf8")
    assert "已复核域名：1" in card and f"核定题量：{WAIT}" in card
    assert f"有效引用率 {WAIT}" in card and "|N0|—|—|—|—|" in card
    with pytest.raises(SystemExit):
        main(args)


def test_hours():
    assert schedule(2.5, 3) == (80, 80/3, {1: 27, 2: 14, 3: 9})
    for pair in [(0, 4), (5, 0), (-1, 3)]:
        with pytest.raises(ValueError):
            schedule(*pair)

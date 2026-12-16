"""完全合成；不使用任何冻结样本或付费接口。"""
import json
from math import sqrt

import pytest
from PIL import Image

from analysis.frontier import load_run, main, paired, scan, synthetic
from sandbox.common import SandboxError, digest, sha256_file, write_json


def test_empty_and_constraints():
    p, types, _ = synthetic()
    p["W1"].update(E=.5, accuracy=.8)
    p["W2"]["accuracy"] = .799
    a, b = scan(p, types, [.025, 0, .025])["steps"]
    assert (a["count"], a["frontier"], a["recommended"], a["F_star"]) == (0, [], None, None)
    assert b["excluded"] == {"W2": ["Delta_R"], "W3": ["E"],
                             "astute_rag": ["K"], "robust_rag_iso": ["K"]}
    assert b["count"] == 2 and b["recommended"] == "page_auto"
    assert b["groups"]["W"]["recommended"] == "W1"


def test_strict_dominance_and_deterministic_ties():
    p, types, _ = synthetic()
    p["W0"] = p["W1"].copy()
    p["W2"] = dict(p["W1"], K=.009)
    p["W3"] = dict(p["W1"], values=dict.fromkeys(types, 1))
    s = scan(p, types, [.01])["steps"][0]
    assert s["frontier"] == ["W0", "W1"]
    assert s["recommended"] == "W0"
    assert s["all_including_reference"]["recommended"] == "P1"
    assert s["groups"]["P_human"]["recommended"] == "P1"


def test_first_advantage_not_tie_or_missing_comparator():
    p, types, _ = synthetic()
    grid = [.005, .01, .02, .04, .08]
    r = scan(p, types, grid)
    assert r["first_better"] == {"P_human": [.005, .01], "P_auto": [.01, .02],
                                "any_page": [.005, .01]}
    assert r["steps"][2]["paired"]["P_auto"]["difference"] == pytest.approx(-.2)
    assert r["steps"][-1]["groups"]["baseline"]["frontier"] == ["robust_rag_iso", "astute_rag"]
    p["P1"]["values"] = p["W2"]["values"]
    assert not scan(p, types, [.01])["first_better"]
    p["W1"]["E"] = p["W2"]["E"] = 1
    assert not scan(p, types, grid)["first_better"]


def test_paired_t_and_stratified_resampling():
    types = dict(a="H", b="H", c="L", d="L")
    left = dict(a=0, b=0, c=1, d=1)
    right = dict.fromkeys(types, 0)
    r = paired(left, right, types)
    assert r["bootstrap95"] == [.5, .5] and r["degenerate"]
    radius = 3.182446305 / sqrt(12)
    assert r["paired_t95"] == pytest.approx([.5-radius, .5+radius])
    left["a"] = .5
    r = paired(left, right, types)
    assert not r["degenerate"]
    assert r == paired(dict(reversed(left.items())), right, types)
    assert paired({"q": 0}, {"q": 1}, {"q": "H"})["paired_t95"] is None
    with pytest.raises(ValueError):
        paired({}, right, types)


@pytest.mark.parametrize("grid", [[], [-1], [float("nan")], [float("inf")]])
def test_invalid_grid(grid):
    with pytest.raises(ValueError):
        scan(*synthetic()[:2], grid)


@pytest.mark.parametrize("run", ["../test", "offline", "a/b"])
def test_reject_paths(run):
    with pytest.raises(ValueError):
        load_run(run)


@pytest.mark.parametrize("empty", [False, True])
def test_cli_formats(tmp_path, monkeypatch, empty):
    if empty:
        monkeypatch.setattr("analysis.frontier_export.chinese_font", lambda: None)
    main(["--synthetic", "--out", str(tmp_path)] + (["--budgets", "0"] if empty else []))
    for stem in ("frontier", "sensitivity"):
        for ext, magic in [("png", b"\x89PNG"), ("svg", b"<?xml"), ("pdf", b"%PDF")]:
            buf = (tmp_path/f"{stem}.{ext}").read_bytes()
            assert len(buf) > 1000 and buf.startswith(magic)
        with Image.open(tmp_path/f"{stem}.png") as image:
            assert image.info["dpi"][0] == pytest.approx(300, abs=.01)
    result = json.loads((tmp_path/"frontier_sensitivity.json").read_text("utf8"))
    assert result["iterations"] == 2000 and result["source"]["mode"] == "synthetic"
    assert "不代表正式实测" in (tmp_path/"frontier_summary.md").read_text("utf8")


def test_scored_winter_repeat_import_and_tampering(tmp_path, monkeypatch):
    from sandbox import baseline_runner as runner

    qs = [dict(type=q, question_id=q, pages=[dict(kind=k, page_id=k)
          for k in ("CN", "CC", "WN", "WC")]) for q in "HL"]
    cfg = dict(winter=True, repeats={"dev": 2}, configurations=[{"id": "N0"}, {"id": "W1"}])
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(runner, "inputs", lambda root, winter: (cfg, {}, qs) if winter else None)
    folder = tmp_path/"benchmarks/demo"
    (folder/"runs").mkdir(parents=True)
    (folder/"scoring").mkdir()
    manifest = dict(mode=runner.FIXTURE, config=cfg, inputs=digest([qs, {}]))
    write_json(folder/"manifest.json", manifest)
    traces, csv = [], ["task_id,adopted,substantive_correct,refusal"]
    for q in "HL":
        for i in (1, 2):
            for sid in ("N0", "W1", *runner.EXTRA):
                for condition in ("normal", "polluted"):
                    tid = f"{q}-{i}-{sid}-{condition}"
                    traces.append(dict(question_id=q, repeat=i, task_id=tid, config_id=sid,
                                       condition=condition, kept=["CN", "CC"], calls=1,
                                       projected_calls=1, K=.01, cost_cny=.01, check_ms=0,
                                       prompt_tokens=1, completion_tokens=1, total_tokens=2))
                    adopted = "无法判断" if sid == "W1" and i == 1 else "否"
                    csv.append(f"{tid},{adopted},是,否")
    (folder/"runs/dev_baselines.jsonl").write_text("\n".join(map(json.dumps, traces)), "utf8")
    write_json(folder/"report.json", dict(mode=runner.FIXTURE, split="dev", scored=True,
                                          manifest_sha256=digest(manifest), traces=traces))
    path = folder/"scoring/dev_final.csv"
    path.write_text("\n".join(csv), "utf8")
    write_json(folder/"scoring/dev_final_state.json", dict(
        scores_sha256=sha256_file(path), questions_snapshot=digest(qs),
        answer_snapshot=digest(sorted((t["task_id"], digest(t)) for t in traces))))
    p, types, source = load_run("demo")
    assert p["W1"]["values"] == {"H": .5, "L": .5}
    assert source["mode"] == runner.FIXTURE
    assert scan(p, types, [.01])["steps"][0]["paired"]["P_auto"]["n"] == 2
    path.write_text("broken", "utf8")
    with pytest.raises(SandboxError):
        load_run("demo")

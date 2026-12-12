from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from app import logic


def test_input_insufficient_and_account():
    assert len(logic.load_real_domain_map()) == 218
    info = logic.evaluate_url_mismatch("https://www.nfra.gov.cn/")
    assert info["页面判定（规则初判）"] == "待补内容" and not info["是否评级错配"]
    assert logic.evaluate_url_mismatch("https://mp.weixin.qq.com/s/abc")["按账号补定"]
    with pytest.raises(ValueError):
        logic.evaluate_url_mismatch("http://127.0.0.1")
    with pytest.raises(ValueError):
        logic.verified_live("../bad")


def test_simulation_never_fills_in_adoption_or_mutates_dev():
    data = logic.get_dev_offline_benchmark_rows()
    actual = logic.decide(data["rows"], cap=1, budget=1)
    assert not any(r["frontier"] for r in actual)
    sim = logic.decide(data["rows"], cap=1, budget=1, simulation=.11)
    assert [r["strategy_id"] for r in sim if r["frontier"]] == ["N0"]
    assert all(r["adopt_upper"] is None for r in sim)
    assert not any(r["acc_drop"] is not None for r in data["rows"])


def test_panel_navigation():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"demo.py"),
                            default_timeout=40).run()
    assert not app.exception and app.metric[0].value == "A"
    app.selectbox[0].select("U · 未覆盖示例").run()
    assert not app.exception and "U 类" in app.info[0].value
    app.radio[0].set_value("02   防御拆解").run()
    assert not app.exception and len(app.dataframe[-1].value) == 10
    app.radio[2].set_value("L · 高权含错").run()
    assert not app.exception
    app.radio[0].set_value("03   成本与前沿").run()
    assert not app.exception and len(app.dataframe[0].value) == 10
    app.radio[1].set_value("交互模拟").run()
    assert not app.exception and "模拟" in app.subheader[0].value
    app.radio[1].set_value("正式实测").run()
    assert not app.exception

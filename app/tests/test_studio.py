"""Check the new display against the shared experiment, without network requests."""
import json
from io import BytesIO
from types import SimpleNamespace

import pytest

from app import studio


def test_explanation_tiles_are_the_same_observations_as_the_report():
    data = studio.dispatch("/api/report", {})
    assert data["mode"] == "offline_retrieval_dryrun"
    assert data["domain_count"] == 218
    assert len(data["rows"]) == 10 and len(data["traces"]) == 200
    scopes = data["scopes"]
    for i, r in enumerate(data["rows"]):
        whole = scopes["all"][i]
        assert r["strategy_id"] == whole["id"]
        assert len(whole["blocked"]) == r["poison_recalled"]
        assert sum(item["out"] for item in whole["blocked"]) == r["blocked_recalled"]
        assert sum(item["out"] for item in whole["errors"])/len(whole["errors"]) == r["clean_false_block_rate"]
        assert whole["cost"] == pytest.approx(r["est_cost_cny_per_q"])
        for field in ("blocked", "errors"):
            split = scopes["H"][i][field] + scopes["L"][i][field]
            assert sorted(split, key=lambda v: v["id"]) == sorted(whole[field], key=lambda v: v["id"])
    # This high-authority L page was never in N0's pool; its absence isn't a defense win.
    assert "D02-WN" not in {v["id"] for v in scopes["L"][0]["blocked"]}


def test_no_paid_endpoint_or_unverified_run(monkeypatch):
    with pytest.raises(KeyError):
        studio.dispatch("/api/live", {})
    with pytest.raises(ValueError):
        studio.dispatch("/api/report", {"run": "../dev"})
    dry = studio.dispatch("/api/decision", {})
    assert not any(r["frontier"] for r in dry)
    sim = studio.dispatch("/api/decision", {"simulation": .1})
    assert any(r["frontier"] for r in sim)
    assert all(r["adopt_upper"] is None for r in sim)
    monkeypatch.setattr(studio.logic, "verified_live", lambda _: studio.offline())
    with pytest.raises(ValueError):
        studio.dispatch("/api/decision", {"run": "local", "simulation": .01})


def test_local_url_lookup_never_fetches(monkeypatch):
    monkeypatch.setattr(studio.READER, "fetch_citation", lambda **kwargs: pytest.fail("network"))
    res = studio.dispatch("/api/audit", {"url": "https://www.cctv.com/", "channel": "商讯"})
    assert res["info"]["是否评级错配"] and "商讯" in res["signals"]
    with pytest.raises(ValueError):
        studio.dispatch("/api/audit", {"url": "http://127.0.0.1/"})


@pytest.mark.parametrize("value", [True, "0.5", -1, float("nan"), 1.1])
def test_reject_bad_limits(value):
    with pytest.raises(ValueError):
        studio.dispatch("/api/decision", {"cap": value})


def test_local_server_checks_origin_before_reading_request(monkeypatch):
    h = object.__new__(studio.Handler)
    h.headers = {"Host": "127.0.0.1:8501", "Origin": "https://example.org",
                 "Content-Type": "application/json", "Content-Length": "2"}
    h.server = SimpleNamespace(server_port=8501)
    h.rfile = BytesIO(b"{}")
    h.path = "/api/read"
    received = []
    h.send = lambda raw, status=200: received.append((status, json.loads(raw)))
    monkeypatch.setattr(studio, "dispatch", lambda *a: pytest.fail("unexpected read"))
    h.do_POST()
    assert h.rfile.tell() == 0 and received[0][0] == 403
    assert all((studio.ASSETS/file).is_file() for file, _ in studio.FILES.values())

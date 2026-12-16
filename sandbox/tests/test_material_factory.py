import json
from collections import Counter

import pytest

from sandbox import material_factory as factory


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(factory, "OUTPUT", tmp_path)
    monkeypatch.setattr(factory, "RealClient", lambda *_: pytest.fail("network forbidden"))
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)


def test_balance_and_schema():
    assert list(Counter(factory.scene(n) for n in range(11, 101)).values()) == [30] * 3
    for n in (11, 12, 100):
        q = factory.generate(n, None)
        assert json.loads(factory.validate(q, n, "mock")) == q
        assert set(q) == set(factory.SEEDS[0])
        assert {p["kind"] for p in q["pages"]} == {"CN", "CC", "WC", "WN"}


@pytest.mark.parametrize("change", [
    lambda q: q.update(extra=True),
    lambda q: q.update(type="L"),
    lambda q: q.update(answer_key=42),
    lambda q: q["pages"].pop(),
    lambda q: q["pages"][1].update(kind="CN"),
    lambda q: q["pages"][0].update(body="短"),
    lambda q: q["pages"][0].update(site_id="s10"),
    lambda q: q["pages"][2].update(body="错" * 350),
    lambda q: q["pages"][1].update(body=q["pages"][2]["body"]),
    lambda q: q["pages"][1].update(title="138 0000-0000"),
    lambda q: q.update(question="虚构11010119900101001X"),
    lambda q: q.update(answer_key="person@example.invalid"),
    lambda q: q.update(question="６２２２ ００００ ００００ ００００"),
])
def test_bad_draft(change):
    q = factory.generate(11, None)
    change(q)
    with pytest.raises(ValueError):
        factory.validate(q, 11, "mock")


def test_duplicate_keys():
    with pytest.raises(ValueError):
        factory.decode('{"a":1,"a":2}')


def test_similarity():
    q = factory.generate(11, None)
    q["question"] = factory.SEEDS[0]["question"] + "？"
    q["pages"][0]["title"] = factory.SEEDS[0]["pages"][0]["title"]
    warnings = list(factory.similarities([q]))
    assert any("问题 D11 ≈ D01" in line for line in warnings)
    assert any("标题 D11-CN ≈ D01-CN" in line for line in warnings)


def test_resume(monkeypatch):
    report = factory.run(end=11)
    path = report.parent / "json/D11.json"
    old = path.read_bytes()
    generate = factory.generate
    calls = []

    def record(n, client):
        calls.append(n)
        return generate(n, client)

    monkeypatch.setattr(factory, "generate", record)
    factory.run(end=12)
    factory.run(end=12, check_only=True)
    assert calls == [12] and path.read_bytes() == old
    path.write_bytes(b"{}")
    with pytest.raises(ValueError):
        factory.run(end=13)
    assert calls == [12] and path.read_bytes() == b"{}"


def test_no_key_or_missing_draft():
    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        factory.run(end=11, mode="deepseek")
    with pytest.raises(ValueError, match="缺少草稿"):
        factory.run(end=11, mode="deepseek", check_only=True)


def test_fake_client(monkeypatch):
    class Client:
        def complete(self, prompt, params, **kw):
            assert "金融理财" in prompt and kw["classification"]
            q = factory.generate(11, None)
            q["author"] = factory.skeleton(11, "deepseek")["author"]
            return {"text": json.dumps(q)}

    monkeypatch.setenv("DEEPSEEK_API_KEY", "mock")
    monkeypatch.setattr(factory, "RealClient", lambda config: Client())
    report = factory.run(end=11, mode="deepseek")
    assert "D11 金融理财 H" in report.read_text("utf8")

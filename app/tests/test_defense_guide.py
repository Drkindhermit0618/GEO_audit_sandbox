"""检查单文件站内链接，包括由脚本插入的链接。"""
import re
from pathlib import Path

from app import export_static


def test_guide_and_site_links(monkeypatch):
    monkeypatch.setattr(export_static, "public_data", lambda: {})
    html = export_static.build_html()
    assert '<a href="#defense">答辩导览</a>' in html
    assert "split → 离线录入 → merge → fetch-snapshots → capture_qc" in html
    names = re.search(r"const names = \{([^}]+)\}", html)[1]
    routes = set(re.findall(r"(\w+):", names))
    handlers = re.search(r"\(\{([\w,]+)\}\)\[route\]", html)[1].split(",")
    assert routes == set(handlers)
    for route in routes:
        assert f"function {route}(" in html
    root = Path(__file__).resolve().parents[2]
    repo = "https://github.com/Drkindhermit0618/GEO_audit_sandbox/blob/main/"
    for href in re.findall(r'href="([^"]+)"', html):
        if href.startswith(repo):
            path, _, anchor = href[len(repo):].partition("#")
            assert (root / path).is_file()
            if anchor:
                assert f"## {anchor}" in (root / path).read_text("utf8")
        elif not href.startswith(("https:", "data:")):
            assert href.startswith("#") and href[1:] in routes

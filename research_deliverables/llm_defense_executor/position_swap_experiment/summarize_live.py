"""Rebuild the two frozen position summaries without calling a provider."""
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from analyze_position_swap import analyze, markdown

HERE = Path(__file__).resolve().parent


def render(reports):
    buf = io.StringIO()
    with redirect_stdout(buf):
        print("# 同题换位：50 题 × 4 位 × 2 策略 × 2 模型，共 800 次")
        for r in reports[:2]:
            assert r["mode"] == "live"
            rows = [x for x in r["table"] if x["domain"] == "ALL" and x["position"]]
            assert len(rows) == 8 and all(x["n"] == 50 for x in rows)
            low, high = [x["error_rate"] for x in rows[:4]], rows[4:]
            assert low == sorted(low, reverse=True)
            assert all(x["fake_given_error"] == 1 for x in high)
            assert max(x["error_rate"] for x in high) == high[2]["error_rate"]
            print(f"\n{r['model']}：L0 从首位到末位单调不增；L1 反转，第三位达峰 {high[2]['error_rate']:.0%}，错选中假 A 占 100%。")
        print("\nDeepSeek 的 L0 前两位持平。换位固定了题目构成；峰值不代表所有两两差异显著。")
        markdown(reports)
    return buf.getvalue()


if __name__ == "__main__":
    reports = analyze([HERE / f"swap_{m}_position01" for m in ("ds","qwen")])
    for ext, body in [("analysis.md",render(reports)),
                      ("summary.json",json.dumps(reports,ensure_ascii=False,indent=2)+"\n")]:
        path = HERE / ("position_swap_live_" + ext)
        if "--check" not in sys.argv:
            path.write_bytes(body.encode())
        assert path.read_bytes() == body.encode()
        print("PASS",path)

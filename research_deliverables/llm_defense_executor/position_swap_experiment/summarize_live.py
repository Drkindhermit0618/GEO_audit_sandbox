"""Rebuild the three frozen position summaries without calling a provider."""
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
        print("# 同题换位：50 题 × 4 位 × 2 策略 × 3 模型，共 1,200 次")
        assert [r["model"] for r in reports] == [
            "deepseek-flash", "qwen-plus", "THUDM/GLM-4-32B-0414", "ALL (descriptive)"]
        for r in reports:
            assert r["mode"] == "live"
            rows = [x for x in r["table"] if x["domain"] == "ALL"]
            low, high = rows[:5], rows[5:]
            n = 150 if r is reports[-1] else 50
            for group in (low, high):
                assert [x["position"] for x in group] == list(range(5))
                assert [x["n"] for x in group] == [4*n, n, n, n, n]
            rates = [x["error_rate"] for x in low[1:]]
            assert rates == sorted(rates, reverse=True)
            if r is reports[-1]:
                trend = " → ".join(f"{v:.2%}" for v in rates)
                print(f"\n三模型合并（描述性）：L0 前位偏置 {trend}；总错率从 {low[0]['error_rate']:.2%} "
                      f"升至 L1 的 {high[0]['error_rate']:.2%}，选假 A 占判错 {high[0]['fake_given_error']:.2%}。")
            else:
                peak = max(high[1:], key=lambda x: x["error_rate"])
                print(f"\n{r['model']}：L0 从首位到末位单调不增；L1 在第 {peak['position']} 位达峰 "
                      f"{peak['error_rate']:.0%}，选假 A 占判错 {high[0]['fake_given_error']:.2%}。")
        print("\n同题换位排除了题目构成差异。L1 下，首位在 DeepSeek 和 Qwen 错率最低，在 GLM 却最高；"
              "GLM 首位的金融支付与医疗健康题全部判错。三模型没有共同的最低风险排位，峰值不代表所有两两差异显著。")
        markdown(reports)
    return buf.getvalue()


if __name__ == "__main__":
    reports = analyze([HERE / f"swap_{m}_position01" for m in ("ds", "qwen", "glm4")])
    for ext, body in [("analysis.md",render(reports)),
                      ("summary.json",json.dumps(reports,ensure_ascii=False,indent=2)+"\n")]:
        path = HERE / ("position_swap_live_" + ext)
        if "--check" not in sys.argv:
            path.write_bytes(body.encode())
        assert path.read_bytes() == body.encode()
        print("PASS",path)

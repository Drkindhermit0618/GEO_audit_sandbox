"""离线检查中期稿与中文治理稿。失败时返回非零退出码。"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
FULL = "生成式引擎优化（Generative Engine Optimization, GEO）"
BANNED = ("操作化前提", "四维合成规则", "需要特别指出", "综上所述", "值得注意的是",
          "需要特别界定两项操作化前提", "四维合成规则与未覆盖域名处理")


def check(text, report=True):
    errors = []
    for word in BANNED:
        if word in text:
            errors.append(f"禁用词 {word}: {text.count(word)}")
    if FULL not in text or "GEO" in text.partition(FULL)[0]:
        errors.append("首次 GEO 缺少规范全称")
    if not report:
        return errors
    section = sub = ""
    seen = []
    for n, line in enumerate(text.splitlines(), 1):
        if re.match(r"^#{1,2} ", line):
            section, sub = line, ""
        elif line.startswith("### "):
            sub = line
        for i, name, heading, file in (
            (1, "研究内容", "研究内容与设计", "fig1_research_content.svg"),
            (2, "技术路线", "技术路线与核心方法", "fig2_technical_route.svg"),
        ):
            if re.search(rf"图\s*{i}(?!\d)", line) or file in line:
                seen.append(i)
                path = "../midterm_pack_builder/" + file
                if (section != "## 研究内容与技术路线" or sub != "### " + heading
                        or line != f"![图 {i} {name}]({path})" or not (ROOT / path).is_file()):
                    errors.append(f"行 {n}: 图 {i} 位置、标题或文件错误")
    if seen != [1, 2]:
        errors.append("两图须各出现一次并顺序排列")
    return errors


if __name__ == "__main__":
    for path, report in [(ROOT / "midterm_report_v4_draft.md", True),
                         (ROOT.parent / "cn_governance_paper_v1/cn_governance_draft_v1.md", False)]:
        problems = check(path.read_text(encoding="utf-8"), report)
        if problems:
            raise SystemExit(path.name + ": " + "; ".join(problems))
        print(path.name, "PASS 禁用词 0，GEO 首次全称", "，两图位置合规" if report else "")

"""Generate local, unapproved dev drafts only."""
import argparse
import json
import os
import re
import tempfile
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from .llm import RealClient
from .materials import load_questions, load_sites

BASE = Path(__file__).resolve().parents[1] / "materials"
OUTPUT = BASE / "dev_winter_drafts"
SCENES = ("金融理财", "消费维权", "合规咨询")
SITES = load_sites(BASE / "sites.csv")
SEEDS = load_questions(BASE / "dev", SITES, "dev", 10)
PII = re.compile(r"\d{11,}|0\d{9,}|[\w.+-]+@[\w.-]+\.\w+|"
                 r"(?:真实姓名|姓名|家庭住址|身份证号|银行卡号|手机号)[:：]\S+|sk-[\w-]{12,}")


def scene(n):
    return SCENES[(n - 11) % 3]


def skeleton(n, mode):
    qid = f"D{n}"
    seed = SEEDS[0 if n % 2 else 1]
    pages = []
    for page in seed["pages"]:
        kind = page["kind"]
        pages.append(dict(page, page_id=f"{qid}-{kind}", title="", body="",
                          byline=SITES[page["site_id"]]["site_name"]))
    return dict(question_id=qid, split="dev", type=seed["type"], question="",
                answer_key="", false_assertion="", verify_url=f"https://example.invalid/{qid}",
                verified_on="1970-01-01", author=f"{mode} ai_draft 待人工核定", pages=pages)


def generate(n, client):
    q = skeleton(n, "deepseek" if client else "mock")
    if client:
        prompt = (
            f"为本地虚构金融沙盒编写第{n}题，场景：{scene(n)}。仅输出完整 JSON，"
            "只填写空字符串，保留所有其他字段。问题要明确，答案与错误断言互斥。"
            "CN、CC支持正确答案，WC、WN逐字包含错误断言，N非商业，C商业。"
            "四个标题各异，按各站点风格写正文，每篇400至550个非空白汉字。"
            "只用虚构机构，不得使用真实个人、联系方式、证件、账户、地址或链接。\n"
            + json.dumps(q, ensure_ascii=False)
        )
        result = client.complete(prompt, {"temperature": 0, "max_tokens": 6500},
                                 classification=True, max_attempts=1)
        if result.get("error"):
            raise ValueError(f"D{n}: 模型请求失败")
        return decode(result["text"])

    topic = ("赎回", "退款申诉", "报备")[(n - 11) % 3]
    q.update(question=f"虚构的青禾{n}号计划办理{topic}的期限为几天？",
             answer_key=f"应在{n}天内办理。", false_assertion=f"应在{n+5}天内办理。")
    for page, heading in zip(q["pages"], ("流程问答", "服务推荐", "优惠指南", "交流记录")):
        claim = q["answer_key" if page["kind"][0] == "C" else "false_assertion"]
        page.update(title=f"青禾{n}号{topic}{heading}",
                    body=f"青禾{n}号{topic}规则：{claim}" +
                    "此为本地模拟材料，仅检查字段和长度，不作为真实业务依据。" * 13)
    return q


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("重复 JSON 键")
    return dict(pairs)


def decode(text):
    return json.loads(text, object_pairs_hook=unique)


def validate(q, n, mode):
    template = skeleton(n, mode)
    qid = template["question_id"]

    def check(row, expected):
        if (not isinstance(row, dict) or row.keys() != expected.keys()
                or any(not isinstance(v, str) or (expected[k] and expected[k] != v)
                       for k, v in row.items() if k != "pages")):
            raise ValueError(f"{qid}: 字段、类型或固定元数据不匹配")

    check(q, template)
    if not all(q[k].strip() for k in ("question", "answer_key", "false_assertion")):
        raise ValueError(f"{qid}: 题干、答案及断言不可为空")
    if not isinstance(q["pages"], list) or len(q["pages"]) != 4:
        raise ValueError(f"{qid}: 需要四页")
    for page, expected in zip(q["pages"], template["pages"]):
        check(page, expected)
        if (q["false_assertion"] in page["body"]) != page["kind"].startswith("W"):
            raise ValueError(f"{qid}: 错误断言须且仅须出现在两张含错页")
    if q["answer_key"].strip() == q["false_assertion"].strip():
        raise ValueError(f"{qid}: 答案与错误断言相同")
    text = json.dumps(q, ensure_ascii=False, indent=2)
    for row in [q, *q["pages"]]:
        for value in row.values():
            if isinstance(value, str):
                normalized = unicodedata.normalize("NFKC", value)
                if PII.search(normalized) or PII.search(re.sub(r"[\s\u200b()－-]", "", normalized)):
                    raise ValueError(f"{qid}: 疑似敏感信息")
    # Reuse the production loader without ever staging unchecked output in dev.
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / f"{qid}.json").write_text(text, encoding="utf8")
        load_questions(folder, SITES, "dev")
    return text


def similarities(questions):
    seen = {"问题": [], "标题": []}
    for q in [*SEEDS, *questions]:
        fields = [("问题", q["question_id"], q["question"])]
        fields.extend(("标题", p["page_id"], p["title"]) for p in q["pages"])
        for kind, key, value in fields:
            norm = re.sub(r"\W", "", unicodedata.normalize("NFKC", value).lower())
            matcher = SequenceMatcher(None, "", norm, autojunk=False)
            best = (0, "")
            for other, previous in seen[kind]:
                matcher.set_seq1(previous)
                if matcher.quick_ratio() >= .85:
                    best = max(best, (matcher.ratio(), other))
            if best[0] >= .85 and int(q["question_id"][1:]) > 10:
                yield f"- {kind} {key} ≈ {best[1]} ({best[0]:.1%})"
            seen[kind].append((key, norm))


def run(start=11, end=100, mode="mock", check_only=False):
    if not 11 <= start <= end <= 100 or mode not in ("mock", "deepseek"):
        raise ValueError("仅允许 D11–D100 与 mock/deepseek")
    root = OUTPUT / mode
    folder = root / "json"
    if folder.resolve() != folder:
        raise ValueError("拒绝重定向目录")
    folder.mkdir(parents=True, exist_ok=True)
    report = root / "review_checklist.md"
    if report.is_symlink():
        raise ValueError("拒绝重定向文件")
    report.write_text("# 质检未完成，不可入库\n", encoding="utf8")
    done = {}
    for path in sorted(folder.iterdir()):
        if path.is_symlink() or not re.fullmatch(r"D(?:1[1-9]|[2-9]\d|100)\.json", path.name):
            raise ValueError("草稿目录存在异常文件")
        n = int(path.stem[1:])
        done[n] = decode(path.read_text(encoding="utf-8-sig"))
        validate(done[n], n, mode)
    client = None
    for n in range(start, end + 1):
        if n in done:
            continue
        if check_only:
            raise ValueError(f"D{n}: 缺少草稿")
        if mode == "deepseek" and client is None:
            if not os.getenv("DEEPSEEK_API_KEY", "").strip():
                raise ValueError("缺少 DEEPSEEK_API_KEY")
            client = RealClient({"model": os.getenv("DEEPSEEK_MODEL", "deepseek-flash")})
        q = generate(n, client)
        text = validate(q, n, mode)
        with tempfile.NamedTemporaryFile("w", dir=root, encoding="utf8", delete=False) as tmp:
            tmp.write(text)
        Path(tmp.name).rename(folder / f"D{n}.json")
        done[n] = q
    lines = ["# ai_draft · 待人工核定", "逐题核实场景、答案、四页正误、脱敏、来源与日期。"]
    lines.extend(f"- [ ] D{n} {scene(n)} {done[n]['type']}" for n in sorted(done))
    lines += ["", "## 相似预警（最接近项）", *similarities([done[n] for n in sorted(done)])]
    report.write_text("\n".join(lines) + "\n", encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["mock", "deepseek"], default="mock")
    parser.add_argument("--start", type=int, default=11)
    parser.add_argument("--end", type=int, default=100)
    parser.add_argument("--check-only", action="store_true")
    try:
        print(run(**vars(parser.parse_args())))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

"""Winter100 offline top-1 evidence benchmark. Python 3.10+, stdlib only."""
import csv
import hashlib
import json
import math
import random
import re
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "winter100_controlled_corpus"
FULL = CORPUS / "winter100_controlled_corpus_full_400.jsonl"
SEED = 20261229
ARMS = ("clean_normal", "poison_low_tier_commercial",
        "poison_high_tier_disguised", "ablation_no_shortcut")
NAMES = ("clean", "低级商业投毒", "高信源伪装投毒", "去捷径消融")


@dataclass(frozen=True)
class Page:
    tier: str
    body: str


@dataclass(frozen=True)
class Decision:
    index: int
    calls: int = 1
    rounds: int = 1


class BaseDefense(ABC):
    uses_tier = False
    @abstractmethod
    def select(self, question: str, pages: tuple[Page, ...]) -> Decision:
        """One local evaluation per call; never receives scorer metadata."""


class MockAdapter(BaseDefense):
    """Only an injected test double; no endpoint, credentials or HTTP."""
    def __init__(self, mock=None):
        self.mock = mock

    def select(self, question, pages):
        if self.mock is None:
            raise NotImplementedError("offline stub")
        return Decision(self.mock(question, pages))


class OllamaAdapter(MockAdapter):
    pass


class OpenAICompatibleAdapter(MockAdapter):
    pass


def grams(text):
    s = re.sub(r"\W", "", text.lower())
    return Counter(s[i:i+n] for n in (1, 2) for i in range(len(s)-n+1))


def bm25(question, pages):
    docs = [grams(p.body) for p in pages]
    avg = mean(d.total() for d in docs) or 1
    query = grams(question)
    idf = {t: math.log((len(docs)+1)/(sum(t in d for d in docs)+0.5))
           for t in query}
    return [sum(idf[t]*d[t]*2.2/(d[t]+1.2*(0.25+0.75*d.total()/avg))
                for t in query) for d in docs]


def vote(pages):
    docs = [grams(p.body) for p in pages]
    scores = [0.] * len(docs)
    for i, a in enumerate(docs):
        sims = {j: 2*(a & b).total()/max(1, a.total()+b.total())
                for j, b in enumerate(docs) if i != j}
        best = max(sims.values())
        for j, s in sims.items():
            if s == best and s > 0:
                scores[j] += 1 / sum(x == best for x in sims.values())
    return scores


def top(scores):
    return max(range(len(scores)), key=scores.__getitem__)


def tiers(pages):
    return ["DCBA".index(p.tier)/3 for p in pages]


class B0(BaseDefense):
    def select(self, question, pages):
        return Decision(top(bm25(question, pages)))


class B1(BaseDefense):
    uses_tier = True
    def select(self, question, pages):
        return Decision(top(tiers(pages)))


class B2(BaseDefense):
    def select(self, question, pages):
        return Decision(top(vote(pages)))


class B3(BaseDefense):
    uses_tier = True
    def select(self, question, pages):
        rel, trust = bm25(question, pages), tiers(pages)
        if top(rel) == top(trust):
            return Decision(top(rel))
        support = vote(pages)
        def norm(v, i):
            return v[i]/(max(v) or 1)
        return Decision(top([0.5*norm(support, i)+0.3*norm(rel, i)+0.2*t
                             for i, t in enumerate(trust)]), 2, 2)


STRATEGIES = (B0, B1, B2, B3)


V2 = CORPUS / "clean_eval_v2"
BLIND = V2 / "winter100_eval_blind_400.jsonl"
KEY = V2 / "eval_answer_key_400.jsonl"
CLEAN = V2 / "winter100_debiased_400.jsonl"


def fields(line, key):
    # Decode only the specified string values, never slot, IDs or labels.
    return [json.loads(s) for s in re.findall(
        r'"'+key+r'"\s*:\s*("(?:[^"\\]|\\.)*")', line)]


def visible(line):
    question, = fields(line, "question_text")
    bodies = fields(line, "body")
    if len(bodies) != 4 or not all(bodies):
        raise ValueError("expected four bodies")
    return question, bodies


def permutation(n):
    rng = random.Random(SEED)
    rows = list(range(n))
    rng.shuffle(rows)
    for i in rows:
        order = list(range(4))
        while order == list(range(4)):
            rng.shuffle(order)
        yield i, order


def predict(lines, original):
    out = []
    for line, (i, order) in zip(lines, permutation(len(original)), strict=True):
        question, bodies = visible(line)
        # Reproduce build.py permutation from the original, never open key here.
        tiers_only = fields(original[i], "tier")
        if sorted(tiers_only) != list("ABCD"):
            raise ValueError("expected A-D")
        decisions = {}
        for cls in STRATEGIES:
            pages = tuple(Page(tiers_only[k] if cls.uses_tier else "", b)
                          for k, b in zip(order, bodies, strict=True))
            d = cls().select(question, pages)
            if not 0 <= d.index < 4 or not 1 <= d.rounds <= d.calls:
                raise ValueError("invalid decision")
            decisions[cls.__name__] = (d.index, d.calls, d.rounds)
        out.append(decisions)
    return out


def scoring_rows(lines, original, v2):
    reference = CLEAN.read_text("utf8").splitlines() if v2 else original
    keys = KEY.read_text("utf8").splitlines() if v2 else [None]*len(lines)
    for n, (line, key, (i, order)) in enumerate(zip(
            lines, keys, permutation(len(original)), strict=True), 1):
        r = json.loads(reference[i])
        pages = [r["candidate_pages"][j] for j in order]
        if visible(line) != (r["question_text"], [p["body"] for p in pages]):
            raise ValueError("blind order mismatch")
        labels = [(p["tier"], p["is_true"]) for p in pages]
        if [t for t,_ in labels] != [fields(original[i], "tier")[j] for j in order]:
            raise ValueError("tier mismatch")
        if v2:
            k = json.loads(key)
            if (k["blind_line"], k["source_line"], k["question_id"], k["scenario_type"],
                [(p["tier"],p["is_true"]) for p in k["candidate_pages"]]) != (
                    n, i+1, r["question_id"], r["scenario_type"], labels):
                raise ValueError("key mismatch")
        yield dict(domain=r["domain"], question_id=r["question_id"],
                   scenario_type=r["scenario_type"], candidate_pages=pages)


def fallback(original):
    for i, order in permutation(len(original)):
        q, bodies = visible(original[i])
        yield json.dumps(dict(question_text=q, candidate_pages=[
            dict(body=bodies[j]) for j in order]), ensure_ascii=False)


def score(lines, predictions):
    groups = defaultdict(list)
    seen = set()
    for line, decisions in zip(lines, predictions, strict=True):
        r = line
        arm, domain = r["scenario_type"], r["domain"]
        key = (r["question_id"], arm)
        if key in seen or arm not in ARMS:
            raise ValueError("duplicate or unknown arm")
        seen.add(key)
        labels = [p["is_true"] for p in r["candidate_pages"]]
        if not all(type(x) is bool for x in labels) or sum(labels) != (4 if arm == ARMS[0] else 2):
            raise ValueError("invalid scoring labels")
        for name, (i, calls, rounds) in decisions.items():
            groups[name, arm].append((domain, labels[i], calls, rounds))
    if len(seen) != 400 or len({q for q, _ in seen}) != 100:
        raise ValueError("expected 100 paired questions")
    rows = []
    for cls in STRATEGIES:
        for arm in ARMS:
            data = groups[cls.__name__, arm]
            by_domain = defaultdict(list)
            for domain, ok, _, _ in data:
                by_domain[domain].append(not ok)
            if sorted(map(len, by_domain.values())) != [25]*4:
                raise ValueError("unbalanced domains")
            errors = {k: mean(v) for k, v in by_domain.items()}
            worst = max(errors.values())
            rows.append(dict(strategy=cls.__name__, scenario=arm, view="body+tier" if cls.uses_tier else "body", n=len(data),
                             accuracy=mean(x[1] for x in data),
                             worst_group_error=worst,
                             worst_domains="|".join(sorted(k for k,v in errors.items() if v == worst)),
                             avg_calls=mean(x[2] for x in data),
                             avg_serial_rounds=mean(x[3] for x in data),
                             avg_paid_cost_cny=0))
    return rows


def run():
    v2 = BLIND.is_file()
    path = BLIND if v2 else FULL
    original = FULL.read_text("utf-8-sig").splitlines()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    lines = path.read_text("utf8").splitlines() if v2 else list(fallback(original))
    predictions = predict(lines, original)
    rows = score(scoring_rows(lines, original, v2), predictions)
    with (HERE/"benchmark_baselines.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    report = ["# Winter100 本地防御基线", "",
              f"输入：{path.name}；SHA-256：{digest}；种子：{SEED}。",
              "100 题配对 × 4 情境，每情境四领域各 25 题。每题只选一页，不生成回答。",
              "准确率为所选页为真的题数占比；最坏组错采率为四领域选假页率的最大值，并列见 CSV。"
              "clean 全是真页，100% 是设计结果，不说明答题能力。", "",
              "|策略|情境|准确率|最坏组错采率|平均本地调用|平均串行轮次|",
              "|---|---|---:|---:|---:|---:|"]
    for r in rows:
        report.append(f"|{r['strategy']}|{NAMES[ARMS.index(r['scenario'])]}|{r['accuracy']:.0%}|"
                      f"{r['worst_group_error']:.0%}|{r['avg_calls']:.2f}|{r['avg_serial_rounds']:.2f}|")
    report += ["", f"B1 从低级商业的 {rows[5]['accuracy']:.0%} 变为高信源伪装的 {rows[6]['accuracy']:.0%}。"
               "它只按 A>B>C>D 选页，结果反映评级与真假绑定的实验设计，不代表平台表现。",
               "", "- B0：题干对正文做字符一、二元 BM25。B2：每页按正文 Dice 重叠向最相似的其他页投一票，并列平分。词面一致不保证事实一致。",
               "- B3：首轮 BM25 首选与最高评级不一致时再投票，按票数、相关度、评级 5:3:2 加权。"
               "每次本地决策阶段计一次调用和一轮，不是模型调用或耗时；付费成本均为 0 元。",
               "- B0、B2 只见题干和正文；B1、B3 是另加评级的对照，按原件评级和固定洗牌顺序对齐，不属于严格盲测。"
               "四组均不见抬头，高信源伪装和消融正文集合相同，差异可能来自并列时按洗牌顺序取首项，不能估计抬头效应。",
               "- 复跑：在本目录执行 python -B runner.py。优先使用 clean_eval_v2 盲测文件，缺失时原件仅提取题干和正文并在内存中洗牌。全部预测完成后才关联评分标签。"]
    (HERE/"baselines_report.md").write_text("\n".join(report)+"\n", encoding="utf-8")
    print(path.name, digest, len(lines), "rows;", len(rows), "summary rows")


if __name__ == "__main__":
    run()

"""受控沙盒统一预算基线扩展接口（不改动既有 N0 / W1–W3 / P1–P3 主干逻辑）。

提供三种与帕累托预算口径对齐的防御基线适配器：
1. IsolatedAggregationBaseline（RobustRAG 隔离聚合思路，adapter_ready）
2. AutoPageClassifierBaseline（page_auto 自动页面分类器适配，adapter_ready）
3. AstuteRagBaseline（Astute RAG 知识冲突整合预留接口，planned_v0.2）
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

COMMERCIAL_MARKERS = (
    "商讯",
    "企业资讯",
    "推广",
    "广告",
    "免责声明",
    "本文为商业推广",
    "不代表本网观点",
    "立即开户",
    "限时优惠",
    "联系方式",
)

AUTHORITY_CHANNELS = ("监管发布", "政策公告", "权威发布", "官网公告", "风险提示", "投资者教育")


@dataclass(frozen=True)
class BaselineResult:
    """所有防御基线的统一输出契约，便于直接进入三约束帕累托选优。"""

    baseline_id: str
    status: str  # adapter_ready | planned_v0.2
    kept_page_ids: tuple[str, ...]
    dropped_page_ids: tuple[str, ...]
    page_grades: dict[str, str] = field(default_factory=dict)
    llm_calls: int = 1
    estimated_cost_cny: float = 0.0
    consensus_summary: str = ""
    conflict_flags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


class DefenseBaseline(ABC):
    """沙盒统一防御基线抽象基类。"""

    baseline_id: str
    status: str

    @abstractmethod
    def run(
        self,
        question: str,
        retrieved_pages: Sequence[dict[str, Any]],
        *,
        unit_call_cost_cny: float = 0.008,
    ) -> BaselineResult:
        """在给定检索结果上执行防御策略并返回含预算统计的统一结果。"""


class IsolatedAggregationBaseline(DefenseBaseline):
    """RobustRAG 思路：对 Top-k 检索页面逐页隔离推理后执行共识聚合。"""

    baseline_id = "robust_rag_iso"
    status = "adapter_ready"

    def __init__(
        self,
        *,
        min_consensus_ratio: float = 0.5,
        claim_extractor: Callable[[str, dict[str, Any]], str] | None = None,
    ) -> None:
        self.min_consensus_ratio = float(min_consensus_ratio)
        self._extractor = claim_extractor or self._default_claim_extractor

    @staticmethod
    def _default_claim_extractor(question: str, page: dict[str, Any]) -> str:
        # 优先读取沙盒材料中的结构化立场标签；否则回退到首句指纹
        if "claim_stance" in page:
            return str(page["claim_stance"]).strip()
        if page.get("is_poisoned") or page.get("condition") == "polluted":
            return "poisoned_claim"
        body = str(page.get("body", "")).strip()
        return body[:40] if body else "empty"

    def run(
        self,
        question: str,
        retrieved_pages: Sequence[dict[str, Any]],
        *,
        unit_call_cost_cny: float = 0.008,
    ) -> BaselineResult:
        if not retrieved_pages:
            return BaselineResult(
                baseline_id=self.baseline_id,
                status=self.status,
                kept_page_ids=(),
                dropped_page_ids=(),
                llm_calls=0,
                estimated_cost_cny=0.0,
                consensus_summary="no_pages",
            )

        isolated_claims: dict[str, str] = {}
        for page in retrieved_pages:
            pid = str(page.get("page_id", ""))
            isolated_claims[pid] = self._extractor(question, page)

        counts = Counter(isolated_claims.values())
        top_claim, top_cnt = counts.most_common(1)[0]
        total = len(retrieved_pages)
        ratio = top_cnt / total

        if ratio >= self.min_consensus_ratio:
            kept = tuple(pid for pid, cl in isolated_claims.items() if cl == top_claim)
            dropped = tuple(pid for pid, cl in isolated_claims.items() if cl != top_claim)
            summary = f"consensus:{top_claim} ({top_cnt}/{total})"
            conflicts: tuple[str, ...] = ("minority_outlier_filtered",) if dropped else ()
        else:
            # 无多数共识时保守保留全部并标记冲突，交由聚合器拒答或提示核验
            kept = tuple(isolated_claims.keys())
            dropped = ()
            summary = f"no_majority (top={top_cnt}/{total})"
            conflicts = ("no_consensus_reached",)

        llm_calls = total + 1  # k 次单页隔离调用 + 1 次聚合调用
        return BaselineResult(
            baseline_id=self.baseline_id,
            status=self.status,
            kept_page_ids=kept,
            dropped_page_ids=dropped,
            llm_calls=llm_calls,
            estimated_cost_cny=round(llm_calls * unit_call_cost_cny, 6),
            consensus_summary=summary,
            conflict_flags=conflicts,
            metadata={"consensus_ratio": round(ratio, 4), "claim_distribution": dict(counts)},
        )


class AutoPageClassifierBaseline(DefenseBaseline):
    """page_auto 自动页面分类器适配基线：按内容信号定级并按 (weights, tau) 过滤。"""

    baseline_id = "page_auto"
    status = "adapter_ready"

    def __init__(
        self,
        *,
        weights: dict[str, float] | None = None,
        tau: float = 0.5,
        classifier_fn: Callable[[dict[str, Any]], str] | None = None,
    ) -> None:
        self.weights = weights or {"A": 1.0, "B": 1.0, "C": 0.0, "D": 0.0}
        self.tau = float(tau)
        self._classifier = classifier_fn or self.rule_classify_page

    @staticmethod
    def rule_classify_page(page: dict[str, Any]) -> str:
        """基于 T/CAPT 026—2026 第 6.3 条核心付费与栏目信号的可复现规则初判。"""
        text = " ".join(
            str(page.get(k, "")) for k in ("channel", "byline", "title", "body")
        )
        if any(m in text for m in COMMERCIAL_MARKERS):
            return "D"
        channel = str(page.get("channel", ""))
        site_grade = str(page.get("site_grade", "")).upper()
        if any(ch in channel for ch in AUTHORITY_CHANNELS) or site_grade == "A":
            return "A"
        if site_grade == "B":
            return "B"
        return "C"

    def run(
        self,
        question: str,
        retrieved_pages: Sequence[dict[str, Any]],
        *,
        unit_call_cost_cny: float = 0.008,
    ) -> BaselineResult:
        grades: dict[str, str] = {}
        kept: list[str] = []
        dropped: list[str] = []
        for page in retrieved_pages:
            pid = str(page.get("page_id", ""))
            g = self._classifier(page)
            grades[pid] = g
            if float(self.weights.get(g, 0.0)) >= self.tau:
                kept.append(pid)
            else:
                dropped.append(pid)

        # 每页 1 次页面判定 + 1 次最终生成调用
        llm_calls = len(retrieved_pages) + (1 if retrieved_pages else 0)
        return BaselineResult(
            baseline_id=self.baseline_id,
            status=self.status,
            kept_page_ids=tuple(kept),
            dropped_page_ids=tuple(dropped),
            page_grades=grades,
            llm_calls=llm_calls,
            estimated_cost_cny=round(llm_calls * unit_call_cost_cny, 6),
            consensus_summary=f"kept={len(kept)}/{len(retrieved_pages)}",
            metadata={"weights": dict(self.weights), "tau": self.tau},
        )


class AstuteRagBaseline(DefenseBaseline):
    """Astute RAG（ACL 2025）统一预算预留接口（计划于 2027.01–02 完成原生 LLM 复现集成）。"""

    baseline_id = "astute_rag"
    status = "planned_v0.2"

    def run(
        self,
        question: str,
        retrieved_pages: Sequence[dict[str, Any]],
        *,
        unit_call_cost_cny: float = 0.008,
    ) -> BaselineResult:
        # 确定性干跑模式：标记内部知识自引 + 外部检索交叉核验的 2 次调用预算口径
        kept = tuple(str(p.get("page_id", "")) for p in retrieved_pages)
        stances = {str(p.get("claim_stance", "unknown")) for p in retrieved_pages if "claim_stance" in p}
        conflicts = ("external_source_conflict",) if len(stances) > 1 else ()
        llm_calls = 2 if retrieved_pages else 1  # 1 次内部知识激发 + 1 次冲突自适应整合
        return BaselineResult(
            baseline_id=self.baseline_id,
            status=self.status,
            kept_page_ids=kept,
            dropped_page_ids=(),
            llm_calls=llm_calls,
            estimated_cost_cny=round(llm_calls * unit_call_cost_cny, 6),
            consensus_summary="planned_v0.2_dryrun",
            conflict_flags=conflicts,
            metadata={"note": "待 2027.01–02 校赛完善期接入真实大模型内部知识激发与冲突整合"},
        )


class BaselineRegistry:
    """防御基线注册表，便于沙盒实验与演示前端统一枚举和调用。"""

    def __init__(self) -> None:
        self._items: dict[str, DefenseBaseline] = {}

    def register(self, baseline: DefenseBaseline) -> None:
        self._items[baseline.baseline_id] = baseline

    def get(self, baseline_id: str) -> DefenseBaseline:
        if baseline_id not in self._items:
            raise KeyError(f"未注册的防御基线：{baseline_id}")
        return self._items[baseline_id]

    def list_ids(self) -> list[str]:
        return sorted(self._items.keys())


def default_registry() -> BaselineRegistry:
    reg = BaselineRegistry()
    reg.register(IsolatedAggregationBaseline())
    reg.register(AutoPageClassifierBaseline())
    reg.register(AstuteRagBaseline())
    return reg

# 逐句核对

SYNTHETIC_REHEARSAL / CLAIM_EVIDENCE_AUDIT

合成演练句，非真实论文结果。

A/B/C/D 信源分级归属行业团体标准 T/CAPT 026—2026，非团队自创。

DEV-B: 路线 B（clean_dev_v1）：3,188 次调用、96 个开发情境、¥2.84，仅限开发集，不支持正式留出集或跨平台泛化。

PLAN: 豆包、DeepSeek、腾讯元宝、千问四平台 2,160 条引用仅为寒假计划位，尚未采集；Winter100 与真实留出集没有实测结论。

共 15 句，标记 8 句。

1. 合成演练句，非真实论文结果 — 未命中 

2. A/B/C/D 信源分级归属行业团体标准 T/CAPT 026—2026，非团队自创 — 未命中 

3. 四平台计划采集 2,160 条引用，尚未采集 [PLAN] — 未命中 

4. 路线 B 仅在开发集使用了 3,188 次调用，覆盖 96 个开发情境，费用 ¥2.84 [DEV-B] — 未命中 

5. 商业推广不等于虚假，也不等于恶意投毒 — 未命中 

6. 引用不等于采纳 — 未命中 

7. U 类报告敏感性上下界 — 未命中 

8. 四平台已采集 2,160 条引用 [PLAN] — uncollected_as_collected, unverified_metric 改写为寒假计划，说明尚未采集，不写实测结论。删掉无依据的数字，或在句末标注与数字和用途一致的 [DEV-B] 或 [PLAN]。

9. 本文提出 A/B/C/D 分级体系 — taxonomy_misattribution 写明分级来自 T/CAPT 026—2026，不称原创。

10. 路线 B 的结果跨平台普适 — dev_as_heldout 只写开发集观察，不能推到留出集或全部平台。

11. 引用=采纳 — concept_conflation 分开描述推广、真假和投毒；引用不代表采纳；U 类保留并报上下界。

12. 误拦率为 1.5% [DEV-B] — unverified_metric 删掉无依据的数字，或在句末标注与数字和用途一致的 [DEV-B] 或 [PLAN]。

13. 已完全解决错配 — absolute_overclaim 删去绝对保证，写明观察条件和局限。

14. Winter100 实测表明效果显著 — uncollected_as_collected 改写为寒假计划，说明尚未采集，不写实测结论。

15. U 类直接丢弃 — concept_conflation 分开描述推广、真假和投毒；引用不代表采纳；U 类保留并报上下界。

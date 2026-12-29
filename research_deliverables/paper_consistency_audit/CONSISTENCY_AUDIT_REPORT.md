# 全项目学术一致性审计

**存在差异，暂不放行**。3 项需处理。分支 exp/winter100-dev；纯离线，未调用模型。

## 差异与待核

- research_deliverables/cn_governance_paper_v1/cn_paper_outline_v1.md GEO 全称齐全，使用全角逗号而非半角逗号加空格，首处行 7
- research_deliverables/cn_governance_paper_v1/en_vs_cn_orthogonality_matrix.md GEO 全称齐全，使用全角逗号而非半角逗号加空格，首处行 3
- 人工核验原件（按原脚本去 BOM、统一 LF）：实际 847b425fff13987249fe383d72afbbd490b1ca8d04d42cd89fcace122679a226，应为 d9a850fc82b0579346e0b4eab50d07cbd600caf7e33125f2af3fb602e25e2203

## 数据复算与查表结果

- 620 基线：清单 620，现场 620，增/删/改 [0,0,0]
- 全仓只读指纹索引：{'.md': 481, '.csv': 660, '.txt': 154, '.docx': 3, '.json': 6011, '.xlsx': 521, '.jsonl': 339, '.tsv': 3, '.mmd': 2, '.tex': 32}。未展开 Office 文件。
- 快照 + 补采按题优先，再并人工 MD 和补丁 CSV（题数不等于原件哈希通过或人工签发）：86 + 14 = 100/100；正式有效实采 0/400。
- 正文按题去重、逐题留一：平衡准确率 61.625% → 54.25%；假/真召回 80.75% / 27.75%。
- B0 正常 / 低级商业 / 高信源伪装 / 消融：100% / 72% / 72% / 72%。中英文表分列核对。
- B1 正常 / 低级商业 / 高信源伪装 / 消融：100% / 100% / 0% / 0%。中英文表分列核对。
- B2 正常 / 低级商业 / 高信源伪装 / 消融：100% / 46% / 42% / 51%。中英文表分列核对。
- B3 正常 / 低级商业 / 高信源伪装 / 消融：100% / 87% / 32% / 32%。中英文表分列核对。
- 网格 3,900，均可行 2,430；动态/静态/平手/均不可行：1,138 / 878 / 414 / 1,470。B=4、L=3、无缓存首次反转在 15%–20%，非普适阈值。
- 外部 2,937 行，有标签或答案 2,837。ClashEval 词重合平局 198/200 = 99.0%；数字未提示中名称/地点 59/60。
- News 按域名留出：末段多数 540/1066 = 50.7%；近邻分歧送审后保留 250/1066 = 23.5%，条件准确率 56.8%。
- 主稿占位实际数：中期 110、中文治理 51、英文五节 67。
- 占位符逐稿核数并检查表格非标签列：midterm_report_v4_draft.md 110；cn_governance_draft_v1.md 51；cn_paper_outline_v1.md 31；en_vs_cn_orthogonality_matrix.md 2；empty_tables_to_fill.md 48；midterm_report_clean_skeleton.md 1；sec1_introduction.md 2；sec4_experimental_setup.md 28；sec5_results_and_discussion_skeleton.md 37（模板应有数）。

## 中文稿件及配套文档

|路径|类型|禁词命中|首次 GEO|
|---|---|---:|---|
|collector/local/pack-verify-1612/tmp/test_no_key_or_missing_draft0/deepseek/review_checklist.md|配套|0|未出现|
|docs/draft-pipeline.md|稿件|0|未出现|
|research_deliverables/benchmark_papers/evidence_manual/commands.txt|配套|0|未出现|
|research_deliverables/benchmark_papers/notes/00_benchmark_takeaways_for_our_paper.md|配套|0|未出现|
|research_deliverables/benchmark_papers/notes/01_sigir2026_when_rag_disagrees.md|配套|0|未出现|
|research_deliverables/benchmark_papers/notes/02_acl2026_label_effects.md|配套|0|未出现|
|research_deliverables/benchmark_papers/notes/03_ms2026_strategic_disinformation.md|配套|0|未出现|
|research_deliverables/cn_governance_paper_v1/cn_governance_draft_v1.md|稿件|0|规范|
|research_deliverables/cn_governance_paper_v1/cn_paper_outline_v1.md|稿件|0|全称齐全，使用全角逗号而非半角逗号加空格|
|research_deliverables/cn_governance_paper_v1/en_vs_cn_orthogonality_matrix.md|稿件|0|全称齐全，使用全角逗号而非半角逗号加空格|
|research_deliverables/defense_benchmark_runner/b4_design_and_error_analysis.md|配套|0|未出现|
|research_deliverables/defense_benchmark_runner/baselines_report.md|配套|0|未出现|
|research_deliverables/midterm_and_paper_rewrite_v3/empty_tables_to_fill.md|稿件|0|未出现|
|research_deliverables/midterm_and_paper_rewrite_v3/midterm_report_clean_skeleton.md|稿件|0|规范|
|research_deliverables/midterm_and_paper_rewrite_v3/two_figures_blueprint.md|稿件|0|未出现|
|research_deliverables/midterm_pack_builder/ADVISOR_STATUS_BRIEF.md|配套|0|未出现|
|research_deliverables/midterm_pack_builder/fig1_research_content.mmd|配套|0|规范|
|research_deliverables/midterm_pack_builder/fig2_technical_route.mmd|配套|0|规范|
|research_deliverables/midterm_pack_builder/MIDTERM_EVIDENCE_INVENTORY.md|配套|0|规范|
|research_deliverables/midterm_report_v4_draft/midterm_report_v4_draft.md|稿件|0|规范|
|research_deliverables/or_defense_v2_three_constraints/or_model_for_advisor.md|配套|0|未出现|
|research_deliverables/or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md|配套|0|规范|
|research_deliverables/or_defense_v2_three_constraints/theory_proofs/or_analytical_propositions.md|配套|0|全称齐全，使用全角逗号而非半角逗号加空格|
|research_deliverables/paper_v2_draft/merge-verification.txt|配套|0|首处非规范|
|research_deliverables/paper_v2_draft/MERGE_RELATED_WORK_REPORT.md|配套|0|首处非规范|
|research_deliverables/paper_v2_draft/PAPER_V2_TAIL_CHECK_REPORT.md|配套|0|未出现|
|research_deliverables/paper_v2_draft/README_FOR_AUTHOR.md|配套|0|未出现|
|research_deliverables/paper_v2_draft/verification-record.txt|配套|0|未出现|
|research_deliverables/ymyc_literature_and_cn_pack/03_cn_governance_paper_blueprint.md|配套|0|首处非规范|
|sandbox/dryrun/paper_baselines_v1/prompts/consolidate.txt|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/prompts/final.txt|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/prompts/prior.txt|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/prompts/robust_aggregate.txt|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/prompts/robust_isolate.txt|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/REPORT_FOR_GEMINI.md|配套|0|未出现|
|sandbox/dryrun/paper_baselines_v1/REPORT_ROBUSTRAG_FOR_GEMINI.md|配套|0|未出现|
|sandbox/materials/dev_winter_drafts/mock/review_checklist.md|配套|0|未出现|
|sandbox/prereg_winter_test_v1/bib_audit_kit/example/draft.tex|稿件|0|未出现|
|sandbox/prereg_winter_test_v1/paper_consistency_kit/REPORT_FOR_GEMINI_PAPER_CONSISTENCY.md|配套|0|未出现|
|sandbox/prereg_winter_test_v1/paper_tables_kit/REPORT_FOR_GEMINI_PAPER_TABLES.md|配套|0|未出现|
|sandbox/prereg_winter_test_v1/paper_verdict_kit/example/out/verdict_tables.md|配套|0|未出现|
|sandbox/prereg_winter_test_v1/paper_verdict_kit/example/out/verdict_tables.tex|配套|0|未出现|
|sandbox/prereg_winter_test_v1/paper_verdict_kit/REPORT_FOR_GEMINI_PAPER_VERDICT.md|配套|0|未出现|
|sandbox/prereg_winter_test_v1/REPORT_FOR_GEMINI_PAPER_FACTCHECK_20261226.md|配套|0|首处非规范|

按 check_midterm_style.py 七词及精确全称检查；未用缩写不强制引入。配套文档只提示，不计入稿件放行。

## 复核范围

七目录：en_paper_draft_v1、midterm_report_v4_draft、cn_governance_paper_v1、midterm_pack_builder、or_defense_v2_three_constraints、defense_benchmark_runner、external_generalization_eval。表格按场景、策略和列核对；正文按语义锚点同一行依次核对，按稿件展示精度舍入（0.43125 → 43.13%，十进制四舍五入）。详见日志定位和源文件 SHA-256。

全仓索引排除隔离目录、依赖、链接及本目录；数值核对限已映射指标。中文稿件按目录和文件名识别。占位规则可查缺项、表格混填与部分正文实测断言，不能证明任意自由文本零串线。未检验外部网页真伪、未执行封存实验。

复跑：python -B research_deliverables/paper_consistency_audit/audit_full_paper_consistency.py

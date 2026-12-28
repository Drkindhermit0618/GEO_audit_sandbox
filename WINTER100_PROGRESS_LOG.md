# Winter100 寒假开跑前离线演练时间线

**SYNTHETIC_REHEARSAL**｜离线验收与科研产出分列。四平台计划的 2,160 条记录与 Winter100 均尚未采集。A/B/C/D 分级归属团体标准 T/CAPT 026—2026，不是平台内部评级。

| 阶段 | 工程进展 | 当阶段离线单测 |
|---|---|---:|
| 核心流水线与前 29 套工具 | 从预注册、双盲标注、统计导出到三柱实证演练，用 pillar_bridge_kit 衔接各柱证据。核心流水线与 29 套工具合计 30 个入口。 | 876/876 |
| 第 21 套：总巡检 | grand_fleet_gate_kit 汇总前述 30 个入口的验收结果，另测巡检台自身。 | 49/49 |
| 第 22–24 套：科研营第五课 | lesson5_provenance_kit 核查来源（55），lesson5_figure_spec_kit 核对图表口径（58），lesson5_briefing_kit 校核汇报材料（71）。 | 184/184 |
| 第 25–27 套：开工前检查 | claim_evidence_matrix_kit 限定证据能支持的主张（69），winter_intake_validator_kit 检查输入（63），outcome_downgrade_kit 在证据不足时降低结论强度（57）。 | 189/189 |

截至第 27 套，按既有验收报告汇总，寒假工程全库共 **37 套（含核心流水线），1,298/1,298 项离线单测通过**。套件编号沿用原报告，不等于累计入口数；父级 33 项回归不重复计入。本次留档未重跑全套测试。

离线通过不代表实采放行或独立审查通过。引用不等于采纳，评级错配不等于防御失效；合成演练不能用于推断平台内部机制或投毒意图。

## 第 28–30 套：离线工具封刀

| 套件 | 验收范围 | 离线单测 |
|---|---|---:|
| 28 · grand_fleet_gate_v2_kit | 复核此前 37 个入口；仅新增巡检台自身测试 | 66/66 |
| 29 · human_arbitration_desk_kit | 合成双盲分歧与仲裁留痕 | 75/75 |
| 30 · citation_archive_auditor_kit | 引用归档完整性与快照漂移 | 80/80 |

按三份既有验收报告汇总，全库 **40 套（含核心流水线），1,519/1,519 项离线单测通过**（1,298 + 66 + 75 + 80）。不重复计入嵌套回归，本轮未重跑全库。正式停止新增离线工具包。

## 科研产出

- [导师汇报包](research_deliverables/advisor_briefing_pack/)：三分钟汇报、追问答辩卡和四周排期。
- [论文 v2](research_deliverables/paper_v2_draft/)：已完成摘要、引言、开发集发现、局限与伦理及结论的顶刊叙事改稿。Route B 仅作探索性证据，独立结果保留占位。
- [预试包](research_deliverables/winter100_pilot_pack/)：15 题清单、设计说明与团队启动指南。预试设计不等于完成采集或获得实采授权。
- 新增两份 YMYC 方法论科研产出包：[运筹学答辩设计](research_deliverables/or_defense_design/)（3 份文档 + 验证日志）与[文献检索及中文治理稿](research_deliverables/ymyc_literature_and_cn_pack/)（3 份文档 + 验证记录）。维持“离线工具链 40 套封刀、仅推进真实科研产出”状态。
- 完成[三篇范文](research_deliverables/benchmark_papers/notes/)（SIGIR 2026、ACL 2026、Management Science 工作稿）的 YMYC 六问拆解，落地 5 处精准改稿（paper_v2_draft/ 4 文件、or_defense_design/ 2 文件）。
- 完成 A/B/C 三路并行科研产出：A 英文主稿在本地完整稿中接入 references.bib 23 条文献（0 未解析引用）；B 新建路线 B 开发集运筹优化原型算例 or_dev_prototype/，发现预算平台区及 r=50% 时无可行解；C 新建正式四域出题素材库 winter100_authoring_kit/。
- 完成 Gemini Neon（Reviewer #2）审稿的 4 处修补，13 页离线 PDF 编译通过。

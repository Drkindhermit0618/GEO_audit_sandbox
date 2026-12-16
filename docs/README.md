# 文档索引

## 2027 大创 / 明理杯 · 4 人团队

- 大创预立项：《AI搜索信源分级的适用边界——四平台引用评级错配测量与受控防御比较》
- 第十三届明理杯：《AI搜索信源分级错配审计与受控防御评测系统》（GEO-Audit & Defense Sandbox）
- [在线演示](https://drkindhermit0618.github.io/GEO_audit_sandbox/) · [采集与收件](../collector/README.md) · [dev 实验卡](../sandbox/DEV_BENCHMARK.md) · [本机运行与静态导出](../app/README.md)
- [v0.4 分级审查与修复](review-v04.md) · [原始任务书](codex-review-pack.md)
- [四人分工及数据管理](../AGENTS.md) · [申报快照](https://github.com/Drkindhermit0618/GEO_audit_sandbox/tree/v0.1-minglibei-submission)

## 中期评审路线

1. [拆分与合并任务](capture-start.md) → [采集质控、盲标与仲裁](capture-qc.md) → [标注边界](annotation-scope.md)
2. [材料与域名人工核定](draft-pipeline.md) → [十策略实验卡](../sandbox/DEV_BENCHMARK.md) · [Astute RAG 实现](../sandbox/sandbox/astute.py) · [tracking 账本与断点](../sandbox/sandbox/tracking.py)
3. [预算扫描、约束与区间](frontier.md) · [核心命令](../README.md#核心命令)

## 团队资料

- [资料导航与 36 条文献题录](resources/README.md) · [采集和标注操作卡](resources/field-card.md) · [域名复核清单](resources/domain-review.csv)

## 工程与复现

架构图按两项研究任务组织。引用审计处理公开链接；策略实验使用独立编写的金融材料。对应的四层工程实现如下：

| 层次 | 模块 | 产物 |
| --- | --- | --- |
| L1 证据处理 | [采集](../collector/) → [收件与复核](../analysis/pilot/) | 页面摘要、哈希、去重记录、评级与标注一致性报告 |
| L2 受控实验 | [实验入口](../sandbox/sandbox/baseline_runner.py) · [策略实现](../sandbox/sandbox/dev_strategies.py) | 同一问题在两种条件下的召回、保留、模型用量和评分记录 |
| L3 统计与选择 | [审计统计](../analysis/pilot/metrics.py) · [策略比较](../sandbox/sandbox/dev_metrics.py) | 错配估计、未定级敏感性上下界、约束筛选和非支配策略 |
| L4 验证与复现 | [工作台](../app/) · [集成测试](../.github/workflows/ci.yml) | 逐页证据、可导出对照表和确定性检索基准 |

**四平台计划**：每平台 240 题 × 2 轮，共 1,920 份回答。成员在本地录入平台已返回的公开引用，提交到收件箱；原始记录、评分和密钥保留在本地。未覆盖域名单列 U 类，先补定再比较。商业内容、事实错误和发布意图分开判断。

**离线复现**：安装[根目录依赖](../requirements.txt)后运行 `make test` 与 `make benchmark-dryrun`。没有 Make 时，可在仓库根目录依次运行：

```sh
python -m pytest analysis/tests -q
python -m pytest sandbox/tests -q
python -m pytest collector/tests -q
python -m pytest app/tests -q
cd sandbox
python -m sandbox.baseline_runner --dry-run --out-json benchmarks/offline/report.json
cd ..
```

**批次与版本**：正式模型调用会产生费用。先用 `make benchmark-plan` 核对预算，再按[实验卡](../sandbox/DEV_BENCHMARK.md)进行授权运行与双人盲评。独立测试集另行封存。复现早期申报版本时用 `git clone -b v0.1-minglibei-submission https://github.com/Drkindhermit0618/GEO_audit_sandbox.git submission`，按该版本的说明操作。

## 规范与设计依据
- [沙盒实验规范](sandbox-spec.md)
- [正式阶段统计设计备忘](formal-stats-memo.md)
- [项目关键决策记录](decisions.md)
- [标注范围与边界说明](annotation-scope.md)
- [CN-GEO 域名覆盖率分析](domain-coverage-zhen.md)
- [沙盒代码评审记录（第一轮）](sandbox-code-review-1.md) / [（第二轮）](sandbox-code-review-2.md)

## 图表资源
- [双路径架构](assets/workflow.svg) · [手机竖版](assets/workflow-compact.svg) · [检索案例](assets/retrieval-case.png) · [回放原文](assets/source-replay.png)
- [研究框架](assets/fig1_framework.png) · [四层工程图](assets/fig2_architecture.png) · [CN-GEO 离线覆盖率](assets/fig3_pilot_coverage.png)

## 历史过程归档
- `archive/application-v3/`：早期申报书修订过程稿、审查意见与导出附件
- `archive/给张老师/`：阶段性统计备忘沟通稿

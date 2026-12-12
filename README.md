# AI搜索信源分级错配审计与受控防御评测系统（GEO-Audit & Defense Sandbox）

[![CI](https://github.com/Drkindhermit0618/GEO_audit_sandbox/actions/workflows/ci.yml/badge.svg)](https://github.com/Drkindhermit0618/GEO_audit_sandbox/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Snapshot](https://img.shields.io/badge/submission%20tag-v0.1--minglibei--submission-informational)

> **项目说明**：本仓库为中南财经政法大学本科生科研与竞赛工程仓库，对应 **第十三届“明理杯”大学生创新创业竞赛（创新类 · H 信息技术 · 科技发明制作）** 与 **2027 年大学生创新创业训练计划预立项项目**（《AI搜索信源分级的适用边界——四平台引用评级错配测量与受控防御比较》）。本仓库为独立公开的开发副本；保留原始提交和附注标签，不向原仓库回写。

---

## 一、系统概览与四层架构

围绕国内首部 GEO 团体标准（`T/CAPT 026—2026`）与网信办《2025版互联网新闻信息稿源单位名单》（1,459 家），本系统聚焦中文生成式 AI 搜索在金融高风险场景下的两类核心问题：
1. **评级粒度错配**：网站域名代理评级与单页内容实际等级不一致（如高权域名下的商业软文搭便车）；
2. **分级防御失效边界**：高信誉官网页面自身含错时，仅靠信源分级无法拦截的风险及其在显式预算与误拦约束下的帕累托选优区间。

系统采用 **L1 证据处理 → L2 受控实验 → L3 统计推断 → L4 验证与复现** 四层模块化工程架构：

![四层模块化工程架构](docs/assets/fig2_architecture.png)

<details>
<summary>点击展开：整体研究与评测框架图 & CN-GEO 离线覆盖率验证图</summary>

![整体研究与评测框架](docs/assets/fig1_framework.png)

![CN-GEO离线覆盖率验证](docs/assets/fig3_pilot_coverage.png)

</details>

---

## 二、先看什么

| 模块 | 可复现的内容 | 还需要什么 |
| --- | --- | --- |
| [四平台采集](collector/README.md) | Excel / JSONL 预检、公开页摘要与 SHA-256、断点、重试、去重、218 条域控规则、收件与合并 | 豆包、DeepSeek、腾讯元宝、千问，计划每平台 240 题 × 2 轮；不自动操作商业搜索平台，未发布实采结果 |
| [受控 dev 对照](sandbox/DEV_BENCHMARK.md) | 10 题 / 40 页，H 与 L 各 5 题，正常与污染配对，七组原生策略 + page_auto、RobustRAG 隔离聚合、Astute RAG 冲突整合 | API 入口与双人盲评流程已接通；真实模型、价格、预算和材料须在正式运行前确认 |
| [答辩演示](app/README.md) | 本地实时查级、逐题追踪、成本图和三约束选优 | 没有正式评分则没有正式前沿。交互模拟单独标示，不代表平台实测 |

页面商业性、事实错误与恶意意图分开处理。代理评级 A/B 且页面等级更低才是本研究的向下错配；U 类待定不能当一致。引用或上下文入选不等于采纳，L 型可能需要超越域名或页面评级的冲突核查。

## 三、快速复现

推荐 Python 3.11 / 3.12，在干净的虚拟环境中运行：

```sh
git clone https://github.com/Drkindhermit0618/GEO_audit_sandbox.git
cd GEO_audit_sandbox
python -m pip install -r requirements.txt
make test
make benchmark-dryrun
make demo
```

没有 make 时，依次运行 `python -m pytest analysis/tests sandbox/tests collector/tests app/tests -q`、进入 sandbox/ 运行 `python -m sandbox.baseline_runner --out-json benchmarks/offline/report.json`，返回根目录用 `python -m streamlit run app/demo.py`。演示默认 [仅本机](http://127.0.0.1:8501)。离线命令不需要密钥。

- Windows 采集：安装依赖后双击 `collector/collect.cmd`，第一次生成空表，再次执行导出。只交回改好唯一名称的记录表，不要把原始数据推送到 Git。
- 正式 dev：先 `make benchmark-plan`，经负责人确认后再按[实验卡](sandbox/DEV_BENCHMARK.md)执行 **会产生 API 费用** 的 live 命令。输出目录 `sandbox/benchmarks/` 默认不入库。
- 规则与复核：[v0.4 问题表](docs/review-v04.md) · [历史审查任务书](docs/codex-review-pack.md) · [协作约定](AGENTS.md)。CI 徽章指向本仓库，不以静态数字替代测试结果。
- 历史复现：另克隆 `git clone -b v0.1-minglibei-submission https://github.com/Drkindhermit0618/GEO_audit_sandbox.git submission`。该标签指向 `d21bf4b`，当时尚无根目录 Makefile，请在提交快照内按当时说明运行。

## 四、指标与目录

检索报告分列 H 商讯、L 高权含错、综合未入选率与 N0 召回后拦截。正常误拦只用正常条件两页。完成盲评后，先按误拦上限、正常题正确率相对 N0 下降 ≤ 0.10、元/题次预算过滤，再同时最小化错误采纳上界与费用。dev 只作开发对照，不推断四平台内部算法。

- `analysis/pilot/`：收件、合并、补定、盲标、κ 与报告。`pilot/`：模板、排班和网站评级表。
- `analysis/formal_design/`：集群设计与功效模拟（`make power-sim`）。
- `sandbox/`：冻结核心与 [dev 扩展](sandbox/DEV_BENCHMARK.md)；`collector/` 和 `app/` 为采集和演示入口。
- [文档索引](docs/README.md) 区分现行操作、历史验收及申报档案。历史快照中的团队与项目名称不替代现行口径。

---

## 五、团队与学术规范说明

- **指导教师**：张子卿（中南财经政法大学信息工程学院大数据管理系 准聘制副教授）
- **团队成员（集体作品 · 4 人协同）**：
  - 阚槿旭（负责人，信息工程学院 计算机类2602班）
  - 王飞林（成员，刑事司法学院 治安学金融犯罪治理实验班2601班）
  - 管心怡（成员，统计与数学学院 统计类2602班）
  - 李奕铭（成员，信息工程学院 管理科学与工程类2602班）
- **测试集隔离与合规声明**：本仓库仅处理公开合规材料与本地虚构金融沙盒语料，不对商业 AI 搜索平台执行对抗注入；正式独立测试集（`sandbox/materials/test/`）及运行锁文件已通过 `.gitignore` 严格排除，避免数据泄漏。

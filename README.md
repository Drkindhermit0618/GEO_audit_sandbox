# AI搜索信源分级错配审计与受控防御评测系统（GEO-Audit & Defense Sandbox）

[![CI](https://github.com/HelloHermit/GEO_bowen/actions/workflows/ci.yml/badge.svg)](https://github.com/HelloHermit/GEO_bowen/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Tests](https://img.shields.io/badge/pytest-203%20passed-brightgreen)
![Snapshot](https://img.shields.io/badge/submission%20tag-v0.1--minglibei--submission-informational)

> **项目说明**：本仓库为中南财经政法大学本科生科研与竞赛工程仓库，对应 **第十三届“明理杯”大学生创新创业竞赛（创新类 · H 信息技术 · 科技发明制作）** 与 **2027 年大学生创新创业训练计划预立项项目**（《AI搜索信源分级的适用边界——四平台引用评级错配测量与受控防御比较》）。为保持申报材料、说明书与历史引用链接稳定，仓库沿用早期名称 `GEO_bowen`。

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

## 二、当前实现状态（三层透明口径）

本仓库严格区分主干已实现、离线待合入与后续规划三层进度，与竞赛说明书及申报材料保持完全一致：

| 阶段层级 | 模块与产出 | 验证状态 |
| --- | --- | --- |
| **1. `main` 主干已实现** | L1 六步幂等审计流水线（`analysis/pilot/`，81 项单测）+ 218 条网站代理评级对照表（`pilot/domain_map.csv`）+ L2 纯本地受控金融沙盒（`sandbox/`，108 项单测，已实现 `N0` / `W` / `P_human` 干预）+ 集群 DEFF 样本量与功效模拟（`analysis/formal_design/power_sim.py`） | 全仓 **189 项自动化单元测试全部通过**（`0 failed / 0 skipped`）；CN-GEO Citation Dataset v2.0.0（191,989 条离线探索）自动匹配直接定级覆盖率由 **37.1%** 提升至 **68.4%**（+31.3 pp，排除账号类引用，仅衡量覆盖率） |
| **2. 离线已适配验证、待合入主干** | 隔离聚合防御补丁（RobustRAG 思路）、自动页面分类器（`page_auto`）、10 题 40 页开发集草稿 | 已完成离线单元测试，待核对定稿后通过 PR 合入 `main` |
| **3. 校赛完善与大创实测规划（2027.01–02）** | 四平台真实预实验采样采集脚手架、Astute RAG 原生基线复现集成、轻量级交互式演示前端 | 计划于寒假完善窗口推进并随主干开源发布（独立测试集封存除外） |

---

## 三、快速复现

### 1. 环境安装与运行全仓测试

```bash
git clone https://github.com/HelloHermit/GEO_bowen.git
cd GEO_bowen
python3 -m pip install -r requirements.txt

# 方式 A：使用 Makefile 一键运行
make test

# 方式 B：直接运行 pytest
pytest analysis/tests -q
PYTHONPATH=sandbox pytest sandbox/tests -q
```

### 2. 复现明理杯 / 大创申报提交快照（`d21bf4b`）

```bash
git checkout v0.1-minglibei-submission
pytest analysis/tests -q
PYTHONPATH=sandbox pytest sandbox/tests -q
```

### 3. 运行正式阶段统计功效模拟

```bash
python3 analysis/formal_design/power_sim.py
```

---

## 四、仓库目录结构

| 目录 / 文件 | 用途说明 |
| --- | --- |
| `analysis/pilot/` | L1 六步幂等审计流水线（`inbox` → `merge` → `supplement` → `prepare` → `kappa` → `finalize` → `report`），含双口径错配与 U 类上下界计算 |
| `analysis/formal_design/` | 正式阶段统计设计与集群 DEFF 功效模拟脚本（`power_sim.py`）及输出基线 |
| `analysis/tests/` | L1/L3 审计与指标单元测试（81 项） |
| `pilot/` | 预实验 Excel 记录模板、任务包与排班生成脚本、218 条域控表（`domain_map.csv`） |
| `sandbox/` | L2 纯本地受控金融沙盒（`sandbox/sandbox/`）、Prompt 模板、开发集示例、验收报告（`ACCEPTANCE.md`）与 108 项单元测试（`sandbox/tests/`） |
| `docs/` | 活跃技术规范（`sandbox-spec.md`、`formal-stats-memo.md`、`decisions.md`、`annotation-scope.md`）、架构图资源（`docs/assets/`）与历史申报归档（`docs/archive/`） |
| `collector/` | 合规采集与公开引用页只读抓取脚手架（SSRF 防护、礼貌限速、SHA-256 快照留痕，5 项单测） |
| `app/` | 明理杯校赛交互式演示前端（Streamlit，`app/logic.py` 4 项单测） |
| `.github/workflows/ci.yml` | GitHub Actions 持续集成工作流，自动运行全仓 4 套 `pytest`（203 项） |

---

## 五、团队与学术规范说明

- **指导教师**：张子卿（中南财经政法大学信息工程学院大数据管理系 准聘制副教授）
- **团队成员（集体作品 · 4 人协同）**：
  - 阚槿旭（负责人，信息工程学院 计算机类2602班）
  - 王飞林（成员，刑事司法学院 治安学金融犯罪治理实验班2601班）
  - 管心怡（成员，统计与数学学院 统计类2602班）
  - 李奕铭（成员，信息工程学院 管理科学与工程类2602班）
- **测试集隔离与合规声明**：本仓库仅处理公开合规材料与本地虚构金融沙盒语料，不对商业 AI 搜索平台执行对抗注入；正式独立测试集（`sandbox/materials/test/`）及运行锁文件已通过 `.gitignore` 严格排除，避免数据泄漏。

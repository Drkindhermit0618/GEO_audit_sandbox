> 这是 v0.4 历史任务书。实际发现、位置与修复见 [复核记录](review-v04.md)。当前 API 及演示验收分别见 [实验卡](../sandbox/DEV_BENCHMARK.md) 和 [面板说明](../app/README.md)。

# Codex 独立代码与设计审查任务书（仓库工程化改造 v0.4）

> **用途**：本文件供项目负责人直接交由 **Codex** 执行独立审查（Review）。所有改造均基于提交基线 `v0.1-minglibei-submission`（`d21bf4b`）向上叠加，**未改动**既有 `analysis/pilot/`、`sandbox/sandbox/experiment.py`、`sandbox/configs.yaml`、`sandbox/materials/*` 及任何独立测试集文件。

---

## 一、待审查改动范围（v0.2 + v0.3 + v0.4 完整增量）

| 模块 | 新增 / 修改文件 | 审查重点 |
| --- | --- | --- |
| **A. 协作规范与文档** | `README.md`、`AGENTS.md`、`CLAUDE.md`、`docs/README.md`、`docs/assets/fig1–3.png`、`docs/archive/` | 是否与 4 人集体作品（阚槿旭、王飞林、管心怡、李奕铭）、三层实现状态、独立测试集隔离红线保持 100% 一致；有无残留过期“博文杯”旧口径或断链 |
| **B1. 合规采集与收件箱桥接（v0.3–v0.4）** | `collector/fetcher.py`、`collector/bridge.py`、`collector/exporter.py`、`collector/models.py`、`collector/tests/test_collector.py`、`collector/tests/test_bridge.py` | 1) DNS 内网解析校验、IPv4 映射 IPv6 与 `_SafeRedirectHandler` 逐跳 SSRF 校验是否存在绕过；2) `decode_html_bytes` 对 UTF-8 / GB18030 中文网页解码；3) `collector/bridge.py` 导出的 `.xlsx` 是否与 `pilot/GEO预实验记录模板.xlsx` 表头一致并被 `analysis.pilot.inbox.classify` 原生识别为 `记录表` |
| **B2. 沙盒基线与离线跑分器（v0.3）** | `sandbox/sandbox/baselines.py`、`sandbox/sandbox/baseline_runner.py`、`sandbox/tests/test_baselines.py`、`sandbox/tests/test_baseline_runner.py` | 1) 是否零破坏既有 `sandbox/ACCEPTANCE.md` 与原 108 项测试；2) `baseline_runner.py` 是否仅只读 `sandbox/materials/dev`、绝不触碰测试集；3) H/L 拦截率、干净页误拦率与帕累托非支配判断逻辑是否严谨，且明确标注“仅离线检索级干跑，非正式 LLM 实测” |
| **C. 校赛演示前端与工程设施（v0.4）** | `app/logic.py`、`app/demo.py`、`app/tests/test_demo_logic.py`、`Makefile`、`.github/workflows/ci.yml` | 1) `app/demo.py` Tab 3 展示真实 `dev` 10 题离线跑分结果并明确区分交互式示意滑块；2) `make test` 与 `make benchmark-dryrun` 在无外网密钥下能否 100% 跑通 |

---

## 二、可直接复制给 Codex 的审查提示词

```text
请你作为本仓库的独立代码与设计审查员（Reviewer），审查基于 v0.1-minglibei-submission（d21bf4b）之后的全部仓库改造提交（v0.2–v0.4，覆盖 AGENTS.md、CLAUDE.md、README.md、collector/、sandbox/sandbox/baselines.py、sandbox/sandbox/baseline_runner.py、app/、Makefile 与 .github/workflows/ci.yml）。

请按以下五项逐一核查并执行验证：
1. 【零破坏性验证】运行 `make test` 与 `make benchmark-dryrun`，确认既有 189 项原测试与全部新增测试全绿（共 210 项），且 `git diff v0.1-minglibei-submission -- sandbox/configs.yaml sandbox/materials/ sandbox/sandbox/experiment.py analysis/pilot/` 为空。
2. 【安全与桥接审查】重点审查 collector/fetcher.py 的多层 SSRF（DNS/IPv6/逐跳重定向）与 GB18030 解码，以及 collector/bridge.py 导出 `.xlsx` 与 `analysis/pilot/inbox.py` 表头/识别逻辑的一致性与原子写入安全性。
3. 【方法学与口径一致性】核对 sandbox/sandbox/baseline_runner.py、sandbox/sandbox/baselines.py 与 app/demo.py：检查 H/L 拦截率、干净页误拦率及三维帕累托公式，确认所有离线干跑输出与交互示意均明确区分于正式 LLM 实测结果。
4. 【文档与协作规范】核对 AGENTS.md、CLAUDE.md、README.md 与 docs/README.md，排查过期“博文杯”残留、5 人旧名单残留或失效路径引用。
5. 【输出格式要求】请按严重级别 [P0 阻断合并] / [P1 建议合并前修复] / [P2 后续优化] 输出审查问题表（必须给出具体文件路径、行号、复现/风险说明与最小修复建议），并在末尾给出明确的合并裁决（PASS / PASS WITH MINOR FIXES / BLOCK）。
```

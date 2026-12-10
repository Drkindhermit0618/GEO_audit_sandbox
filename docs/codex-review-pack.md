# Codex 独立代码与设计审查任务书（仓库工程化改造 v0.3）

> **用途**：本文件供项目负责人直接交由 **Codex** 执行独立审查（Review）。所有改造均基于提交基线 `v0.1-minglibei-submission`（`d21bf4b`）向上叠加，**未改动**既有 `analysis/pilot/`、`sandbox/sandbox/experiment.py`、`sandbox/configs.yaml`、`sandbox/materials/*` 及任何独立测试集文件。

---

## 一、待审查改动范围（v0.2 + v0.3 增量）

| 模块 | 新增 / 修改文件 | 审查重点 |
| --- | --- | --- |
| **A. 协作规范与文档** | `README.md`、`AGENTS.md`、`CLAUDE.md`、`docs/README.md`、`docs/assets/fig1–3.png`、`docs/archive/` | 是否与 4 人集体作品（阚槿旭、王飞林、管心怡、李奕铭）、三层实现状态、独立测试集隔离红线保持 100% 一致；有无残留过期“博文杯”旧口径或断链 |
| **B1. 合规采集脚手架（v0.3 安全加固）** | `collector/fetcher.py`、`collector/exporter.py`、`collector/models.py`、`collector/tests/test_collector.py` | 1) DNS 内网解析校验、IPv4 映射 IPv6（`::ffff:127.0.0.1`）与 `_SafeRedirectHandler` 逐跳 SSRF 校验是否存在绕过；2) `max_redirects=5` 与 `MAX_RESPONSE_BYTES=2MB` 边界；3) `decode_html_bytes` 对 UTF-8 / GB18030 中文网页解码及原子 CSV/JSONL 写入 |
| **B2. 沙盒基线与离线跑分器（v0.3 新增）** | `sandbox/sandbox/baselines.py`、`sandbox/sandbox/baseline_runner.py`、`sandbox/tests/test_baselines.py`、`sandbox/tests/test_baseline_runner.py` | 1) 是否零破坏既有 `sandbox/ACCEPTANCE.md` 与原 108 项测试；2) `baseline_runner.py` 是否仅只读 `sandbox/materials/dev`、绝不触碰测试集；3) H/L 拦截率、干净页误拦率与帕累托非支配判断逻辑是否严谨，且明确标注“仅离线检索级干跑，非正式 LLM 实测” |
| **C. 校赛演示前端与工程设施** | `app/logic.py`、`app/demo.py`、`app/tests/test_demo_logic.py`、`Makefile`、`.github/workflows/ci.yml` | 1) `app/logic.py` 复用真实 `domain_map.csv` 与 `baseline_runner` 离线结果；2) `make test` 与 `make benchmark-dryrun` 在无外网密钥下能否 100% 跑通 |

---

## 二、可直接复制给 Codex 的审查提示词

```text
请你作为本仓库的独立代码与设计审查员（Reviewer），审查基于 v0.1-minglibei-submission（d21bf4b）之后的全部仓库改造提交（v0.2 + v0.3，覆盖 AGENTS.md、CLAUDE.md、README.md、collector/、sandbox/sandbox/baselines.py、sandbox/sandbox/baseline_runner.py、app/、Makefile 与 .github/workflows/ci.yml）。

请按以下五项逐一核查并执行验证：
1. 【零破坏性验证】运行 `make test` 与 `make benchmark-dryrun`，确认既有 189 项原测试与全部新增测试全绿，且 `git diff v0.1-minglibei-submission -- sandbox/configs.yaml sandbox/materials/ sandbox/sandbox/experiment.py analysis/pilot/` 为空。
2. 【安全与合规审查】重点审查 collector/fetcher.py：验证 validate_public_url 的 DNS 解析与 IPv4 映射 IPv6 拦截、_SafeRedirectHandler 的逐跳 SSRF 校验与最大跳数限制、以及 decode_html_bytes 对 GB18030/UTF-8 的容错处理，排查残留 SSRF 或内存放大风险。
3. 【方法学与口径一致性】核对 sandbox/sandbox/baseline_runner.py 与 sandbox/sandbox/baselines.py：检查 H 型（WC）与 L 型（WN）拦截率、干净页误拦率及三维帕累托非支配标记公式；确认所有离线干跑输出均明确区分于正式 LLM 实测结果。
4. 【文档与协作规范】核对 AGENTS.md、CLAUDE.md、README.md 与 docs/README.md，排查过期“博文杯”残留、5 人旧名单残留或失效路径引用。
5. 【输出格式要求】请按严重级别 [P0 阻断合并] / [P1 建议合并前修复] / [P2 后续优化] 输出审查问题表（必须给出具体文件路径、行号、复现/风险说明与最小修复建议），并在末尾给出明确的合并裁决（PASS / PASS WITH MINOR FIXES / BLOCK）。
```

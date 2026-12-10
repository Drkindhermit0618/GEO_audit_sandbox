# Codex 独立代码与设计审查任务书（仓库工程化改造 v0.2）

> **用途**：本文件供项目负责人直接交由 **Codex** 执行独立审查（Review）。所有改造均基于提交基线 `v0.1-minglibei-submission`（`d21bf4b`）向上叠加，未改动既有 `analysis/pilot/`、`sandbox/sandbox/experiment.py`、`sandbox/configs.yaml` 及任何测试集文件。

---

## 一、待审查改动范围

| 模块 | 新增 / 修改文件 | 审查重点 |
| --- | --- | --- |
| **A. 协作规范与文档** | `README.md`、`AGENTS.md`、`CLAUDE.md`、`docs/README.md`、`docs/assets/fig1–3.png`、`docs/archive/` | 是否与 4 人集体作品（阚槿旭、王飞林、管心怡、李奕铭）、三层实现状态、独立测试集隔离红线保持 100% 一致；有无残留过期“博文杯”旧口径或断链 |
| **B1. 合规采集脚手架** | `collector/__init__.py`、`models.py`、`fetcher.py`、`exporter.py`、`__main__.py`、`tests/test_collector.py` | 1) SSRF 防护是否存在绕过（如 DNS 重绑定、IPv6 保留段、302 跳转至内网）；2) 限速与 2 MB 响应截断是否安全；3) 原子写入与 CSV 字段是否与 `pilot/` 模板及 `analysis/pilot/` 对齐 |
| **B2. 沙盒基线扩展接口** | `sandbox/sandbox/baselines.py`、`sandbox/tests/test_baselines.py` | 1) 是否零破坏既有 `sandbox/ACCEPTANCE.md` 与 108 项原测试；2) `IsolatedAggregationBaseline`、`AutoPageClassifierBaseline` 与 `AstuteRagBaseline` 的调用次数/费用统计口径是否统一且诚实标注 `adapter_ready` / `planned_v0.2`；3) H/L 两型对抗边界是否存在过度简化风险 |
| **C. 校赛演示前端** | `app/logic.py`、`app/demo.py`、`app/README.md`、`app/tests/test_demo_logic.py` | 1) 是否直接复用真实 `pilot/domain_map.csv` 与 `analysis.pilot.domains`；2) Tab 3 帕累托示意数据是否清晰标注“非真实实测数据”，避免答辩/评审误解；3) 非支配解排序与边界条件是否正确 |
| **工程基础设施** | `requirements.txt`、`pyproject.toml`、`Makefile`、`.github/workflows/ci.yml` | Python 3.11 依赖兼容性、CI 能否无外网密钥跑通全仓 4 套测试 |

---

## 二、可直接复制给 Codex 的审查提示词

```text
请你作为本仓库的独立代码与设计审查员（Reviewer），审查基于 v0.1-minglibei-submission（d21bf4b）之后的全部仓库改造提交（覆盖 AGENTS.md、CLAUDE.md、README.md、collector/、sandbox/sandbox/baselines.py、app/、Makefile 与 .github/workflows/ci.yml）。

请按以下五项逐一核查并执行验证：
1. 【零破坏性验证】运行 `make test`，确认既有 189 项原测试（analysis/tests 81 项 + sandbox/tests 原 108 项）与新增测试全部通过，且未改动 sandbox/configs.yaml、sandbox/materials/sites.csv 或任何受保护基线资产。
2. 【安全与合规审查】重点审查 collector/fetcher.py 的 URL 校验与跳转处理（特别关注重定向跳转至内网/回环地址、IPv6 私有地址、编码解码异常与大响应体内存边界），检查是否存在违背 AGENTS.md 合规红线的风险。
3. 【方法学与口径一致性】核对 sandbox/sandbox/baselines.py 与 app/demo.py：检查 RobustRAG（隔离聚合）、page_auto、Astute RAG（planned_v0.2）的预算计数与状态标注是否与说明书/README 三层口径一致；检查 app/demo.py Tab 3 示意数据是否明确区分于真实实验结果。
4. 【文档与协作规范】核对 AGENTS.md、CLAUDE.md、README.md 与 docs/README.md，排查过期“博文杯”残留、5 人旧名单残留或失效路径引用。
5. 【输出格式要求】请按严重级别 [P0 阻断合并] / [P1 建议合并前修复] / [P2 后续优化] 输出审查问题表（必须给出具体文件路径、行号、复现/风险说明与最小修复建议），并在末尾给出明确的合并裁决（PASS / PASS WITH MINOR FIXES / BLOCK）。
```

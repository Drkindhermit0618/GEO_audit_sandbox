# v0.4 合并前复核与修复记录

**审查对象**：`7386ea5` 相对 `v0.1-minglibei-submission`（`d21bf4b`）。下列行号是修复前的位置，可用 `git show 7386ea5:路径` 复查。该审查仅面向公开代码和开发集，不是独立测试集验收。

| 级别 | 位置 | 复现或风险 | 修复与回归 |
|---|---|---|---|
| P0 阻断 | `collector/bridge.py:117–132,177`；`analysis/pilot/workbooks.py:64–65` | 两表文件能通过 classify，merge 却无条件读取执行顺序和问题清单 | 采集与桥接 CLI 输出四表，计划为空时只写模板表头；送入真实 sort_inbox → merge 回归，不改分析代码。 |
| P0 阻断 | `sandbox/sandbox/baseline_runner.py:188–201`；`baselines.py:82–86` | 从 kind 生成真假立场，连原编号也含 WC/WN，干跑共识偷看答案 | 仅可见字段与临时编号进入策略；金标仅给作者上界和事后计分。SDK 替身检查全部请求。 |
| P0 阻断 | `collector/fetcher.py:213–223` | 校验域名后连接层会再次解析，默认代理路径也不受本地地址检查约束 | 每跳固定已核验公有地址，保留主机证书核验与礼貌间隔；混合地址拒绝。离线替身验证，无需访问真实站点。 |
| P1 合并前 | `collector/fetcher.py:222,294` | 超限正文被截断后仍记为成功；HTTP 声明编码丢失 | 只接受完整、非空、有界 200 响应；传递 HTTP charset，回归中文与头部声明。 |
| P1 合并前 | `collector/bridge.py:137–161,197`；`exporter.py:59` | 空链接被静默删除，标题与回答可能成为 Excel 公式，备注只有 12 位哈希 | 全批预检；XLSX 显式存文本，CSV 处理危险前缀；保留全长哈希和失败行，校验后替换。 |
| P1 合并前 | `sandbox/sandbox/baseline_runner.py:80–128,166,215`；`baselines.py:117` | 原表 N0 正常误拦显示 5%，实际来自污染条件；N0 自然漏召 45% 也会被误解为防御；平票取首项 | 正常/污染分别执行，N0 正常误拦与额外拦截均为 0%；分列未入选率与召回后拦截，严格多数才过滤。 |
| P1 合并前 | `app/demo.py:70,101–114`；`baseline_runner.py:51–76` | 非错配误写为“一致”；页面三维星标无法证明正常正确率，滑块可放宽到 0.20 | 待补内容、U 类和按账号判定分开；固定 ΔR ≤ 0.10，完整双人评分后才报告正式前沿。 |
| P1 合并前 | `.github/workflows/ci.yml:27–40`；`requirements.txt:2` | 原提交远端失败于采集测试步骤；本地 pandas 3.0.1 + Arrow 在无引用表合并时报类型错误 | 统一 CI 与本机 make 目标，python -m pytest、明确导入路径，锁定 pandas 2.x 系列与 jieba 所需依赖。未将本地失败原因推定为远端原因。 |
| P2 优化 | `README.md:3–8,35–41,88–90`；`CLAUDE.md:6,14` | 203/189 项、原仓库徽章、已开发模块仍列规划，旧标签上没有 Makefile | 当前入口改用新仓库、4 人团队及三类证据说明。历史材料与标签原样保留。 |

## 证据与范围

- 完整 bundle 含 106 次提交和 1 个附注标签。原版在 Python 3.12、pandas 2.3.3 下四套测试 81 + 115 + 9 + 5 = 210 通过，原版 `make benchmark-dryrun` 读到 H/L 各 5 题。首次依赖未就绪、临时目录权限以及 pandas/Arrow 问题均经环境隔离重试。
- 新增回归见 `collector/tests/test_batch.py`、`sandbox/tests/test_dev_comparison.py` 和 `app/tests/test_panel.py`。本轮未实采商业平台，使用本地模拟传输和真实 dev 语料，不把 340 次模拟 SDK 请求计为真实 API 跑分。
- `git diff --exit-code v0.1-minglibei-submission -- sandbox/configs.yaml sandbox/materials/ sandbox/sandbox/experiment.py analysis/pilot/ sandbox/ACCEPTANCE.md` 应为空。未打开独立测试集。
- 实现者参与了本次复核与修复，不能代替独立复核。正式批次前需负责人确认材料、预算和盲评安排。

**原版合并裁决：BLOCK。** 上表问题在新仓库逐项修复并回归，不向原仓库合并。新版独立放行仍由负责人组织。

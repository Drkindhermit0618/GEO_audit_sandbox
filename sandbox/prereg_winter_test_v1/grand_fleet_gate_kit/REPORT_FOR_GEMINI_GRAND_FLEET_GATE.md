# 第 21 套 · 寒假开跑总巡检验收

**GO** · SYNTHETIC / OFFLINE_FLEET_GATE。仅代表离线工程就绪，不替代寒假真实采集与双盲人工复核。

分支 exp/winter100-dev，工作基点 47f1b019468aa916e3ba074f4d6d15c25c095cef，未提交、未推送。
Python 3.12.14 / win32，标准库，固定子进程哈希种子 0。运行入口：在本目录执行
python -B -X utf8 acceptance.py。验收进程调用各模块 main，逐套另启解释器。

## 口径与实跑

共 30 个顶层入口，876/876 通过，失败 0、跳过 0。本包 49/49，原父目录另行回归 33/33，均不重复加总。
父级 verify_p1.py 统一发现三组父级用例；29 个子目录各一个顶层测试。
blind_review_270_pack 是辅助材料，无独立测试。未纳入本包自身。嵌套回归只计其外层用例。
秒数包含复制、启动和清理，仅进日志和本报告。

|套件|脚本|总数|通过|失败含错误|跳过|退出码|秒|
|---|---|---:|---:|---:|---:|---:|---:|
|parent|verify_p1.py|33|33|0|0|0|10.138|
|answer_blind_kit|test_answer_blind.py|15|15|0|0|0|11.193|
|artifact_card_kit|test_artifact_card.py|34|34|0|0|0|0.650|
|authoring_qa_kit|test_authoring_qa.py|10|10|0|0|0|2.210|
|bib_audit_kit|test_bib_audit.py|37|37|0|0|0|0.486|
|blind_hint_kit|test_blind_hint.py|11|11|0|0|0|2.616|
|blind_submission_kit|test_blind_submission.py|35|35|0|0|0|1.256|
|budget_sim_kit|test_budget_sim.py|19|19|0|0|0|3.187|
|defense_pareto_kit|test_defense_pareto.py|58|58|0|0|0|0.820|
|domain_mismatch_kit|test_domain_mismatch.py|44|44|0|0|0|0.625|
|error_casebook_kit|test_error_casebook.py|37|37|0|0|0|0.585|
|full_fleet_gate_kit|test_full_fleet_gate.py|35|35|0|0|0|3.945|
|geo_briefing_kit|test_geo_briefing.py|31|31|0|0|0|3.559|
|model_adapter_kit|test_model_adapter.py|16|16|0|0|0|3.657|
|paper_consistency_kit|test_paper_consistency.py|32|32|0|0|0|2.388|
|paper_tables_kit|test_paper_tables.py|8|8|0|0|0|5.237|
|paper_verdict_kit|test_paper_verdict.py|71|71|0|0|0|0.695|
|pillar_bridge_kit|test_pillar_bridge.py|72|72|0|0|0|2.445|
|platform_citations_kit|test_citations_kit.py|9|9|0|0|0|0.863|
|rebuttal_tracker_kit|test_rebuttal_tracker.py|31|31|0|0|0|2.057|
|release_package_kit|test_release_package.py|12|12|0|0|0|0.436|
|shortcut_autograde_kit|test_shortcut_audit.py|56|56|0|0|0|0.759|
|snapshot_archive_kit|test_snapshot_archive.py|13|13|0|0|0|3.597|
|stats_sensitivity_kit|test_stats_sensitivity.py|31|31|0|0|0|17.266|
|suite_health_kit|test_suite_health.py|4|4|0|0|0|30.857|
|suite_master_check_kit|test_suite_master_check.py|25|25|0|0|0|26.180|
|winter_checkpoint_kit|test_winter_checkpoint.py|42|42|0|0|0|2.889|
|winter_collab_kit|test_winter_collab.py|14|14|0|0|0|7.219|
|winter_ops_runbook_kit|test_winter_ops_runbook.py|27|27|0|0|0|59.654|
|winter_rehearsal_kit|test_winter_rehearsal.py|14|14|0|0|0|91.249|

## 核心实证→桥接→裁决主链路

defense_pareto, domain_mismatch, paper_verdict, pillar_bridge, shortcut_autograde 五套 example/out 均通过。以开发前指纹锁定原件，逐件查长度、散列和清单自哈希；
前两套按自项归零规则，其余按去除自哈希的规范 JSON。逐项回查 bridge_provenance 的合成输入来源。
这是文件级联调验真，不是对真实平台效果的检验。

## 隔离与复核

开发前 baseline.json SHA-256：be18ad47733cbeee6b13cf0389e60ee395890c92503fd6877c7e427c79db7f75。620 保护文件与 374 既有文件（协议在两组重叠）开发前、验收前、结束后三方两两对比，
新增/删除/变化均 [0, 0, 0]。无临时目录或缓存残留。仅白名单开发材料，未读取独立测试集。
socket_events=0，api_calls=0，费用 ¥0.00。旧测试打印的预算、节点和模拟传输不是外部调用。
无服务商密钥传入；网络审计覆盖子解释器，阻断探针独立计数。审计钩子面向受信脚本和单写者，不是系统级沙箱。

旧测试向自身目录写入，故工作目录为包内验真副本；冻结清单的套件按各自历史视图选取现有同哈希文件，不改其代码。
直接执行 full_fleet_gate 与 suite_master_check 顶层测试，保留用例内部回归。嵌套启动器仅转发核准脚本，
不执行传入的 -c 代码；按旧协议回传 AUDIT。引用模板复用已有 xlsx_io 标准库适配器，不表示通用 Excel 兼容。
父级另用 runpy 直接运行原脚本，重定向 tempfile 及显式临时路径。
初跑暴露镜像依赖不全、旧启动参数不兼容、模拟 stat 字段不足与 Windows 沙箱 WinError 5；已补齐依赖、调整启动及检查顺序，
在获准的沙箱外离线验收中实测真实硬链接拒绝。真实符号链接创建遇 WinError 1314，未声称实链通过；采用 Path.is_symlink 与文件、目录重解析点模拟。

首次全量验收正确判 NO_GO：健康套件的隔离副本多出两个相邻套件的日志，运行手册的 runbook_cli.py 未列入白名单，
旧演练要求临时输出在模拟仓库之外。调整为组装镜像时补齐协作依赖、不在子进程动态补日志，核对脚本哈希后放行运行手册，
演练在包内隔离区另建 r/sandbox 子树。原始失败记录保留，以下结论以最后一段 CURRENT 完整实跑为准。

## 建包与回滚

scan 只向 stdout 输出 JSON，build 默认写 example/out，verify 校验归档本身，不表示重新实跑。
重复建包退出 2；合法 --force 成功。逐一改动五件时 verify、强制覆盖及回滚均退出 2，保留现场。
恢复原字节后预演不变、真实回滚只移除五件，note.txt 保留；单测另验 other.bin。
仅强制覆盖和重建复用本轮内存结果，未从外部快照导入。重建 5/5 逐字节及 SHA-256 相同。
清单自哈希不是数字签名，须独立保管基线与日志。

|example/out 文件|字节|SHA-256|
|---|---:|---|
|grand_fleet_summary.json|7171|6b39a43e5a5d45a2cd9425bb6823dabb61685e278c834f294899a9e4c809ccea|
|grand_fleet_tables.md|1962|3b77226915f483cfa6cb9fb7694d2edb7ae1c8dff6e18e4a7d5c4a5e29822598|
|grand_fleet_tables.tex|2636|e3afb633cca5235ee4def23491d7aa9b3a9ebf4fa6e0ac368a9904f461c8c4a7|
|grand_fleet_report.html|5250|bfa0d56dff0ef954de883ed582ae32586cd8627de39fe5b6e81a989483200f64|
|grand_fleet_manifest.json|679|f027097c02697170f8264c32b7d9f1ce008ea510d3923b8244ac64747ace16cf|

A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创

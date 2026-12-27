# GEO 寒假统一总巡检验收

分支 exp/winter100-dev。17 套实跑，共 299 项，通过 299，失败 0，跳过 0。本包另测 25/25；独立复跑 verify_p1.py 33/33。后两项不重复计入总数。

|套件入口|通过|失败|跳过|退出码|秒|socket|
|---|---:|---:|---:|---:|---:|---:|
|verify_p1.py|33|0|0|0|10.453|0|
|platform_citations_kit/test_citations_kit.py|9|0|0|0|1.063|0|
|paper_tables_kit/test_paper_tables.py|8|0|0|0|5.016|0|
|authoring_qa_kit/test_authoring_qa.py|10|0|0|0|2.64|0|
|winter_collab_kit/test_winter_collab.py|14|0|0|0|4.25|0|
|model_adapter_kit/test_model_adapter.py|16|0|0|0|3.688|0|
|snapshot_archive_kit/test_snapshot_archive.py|13|0|0|0|8.625|0|
|release_package_kit/test_release_package.py|12|0|0|0|0.922|0|
|blind_hint_kit/test_blind_hint.py|11|0|0|0|1.0|0|
|suite_health_kit/test_suite_health.py|4|0|0|0|37.859|0|
|winter_rehearsal_kit/test_winter_rehearsal.py|14|0|0|0|86.875|0|
|answer_blind_kit/test_answer_blind.py|15|0|0|0|15.359|0|
|budget_sim_kit/test_budget_sim.py|19|0|0|0|4.141|0|
|paper_consistency_kit/test_paper_consistency.py|32|0|0|0|5.875|0|
|winter_ops_runbook_kit/test_winter_ops_runbook.py|27|0|0|0|78.891|0|
|stats_sensitivity_kit/test_stats_sensitivity.py|31|0|0|0|19.515|0|
|rebuttal_tracker_kit/test_rebuttal_tracker.py|31|0|0|0|10.297|0|

## 核查范围

按顶层 unittest 统计，不重复累加健康检查和演练的嵌套回归。自动扫描未发现未注册或缺失入口，父目录三个测试模块由 verify_p1.py 发现。

写前、全量前后、交付复核：保护清单 620/620、父目录 150/150（排除本包），各自新增、删除、变更均为 0。协议文件在两组内重叠。只读取既定开发池、dryrun、runs 与本项目预注册目录，未使用独立测试集。

本地 Python 3.12 标准库，子解释器通过 worker.py 再注入 socket 审计和写入边界；每套独立临时目录退出清理。socket 事件 0、API 0、费用 ¥0.00。未安装第三方包。未提交、未推送。

首轮退出 1：旧 XLSX 依赖缺失、旧包限制输出位置、嵌套回归受影响。中间诊断另发现校验类型字段、开发输入副本缺失。第二次全量 298/299，嵌套业务脚本未载入 XLSX 兼容层；修正 -c 启动参数定位后单独复测穿行，再完整重跑。保留两次失败记录，不计入最终成绩。最终两套表格测试及其嵌套调用使用 xlsx_io.py 读写实际 ZIP/XML 和既有模板，并非对第三方 openpyxl 的验收，也不支持任意工作簿。

演练和运维套件按各自冻结清单选取当前同名文件创建隔离副本，预算和敏感性套件在包内镜像运行。未改写旧脚本或旧断言；完整父目录另由外层核查。其余套件直接运行原入口。

WinError 1314，真实创建未获授权；采用受控 Path.is_symlink 模拟，另测重解析点属性。

独立副本回滚：dry-run 前后摘要一致，实际清除后保留人工改动和目录，未改动产物及清单移除。清单用于检测内容差异，不是数字签名。

## 本目录复现

    python -B -X utf8 test_suite_master_check.py
    python -B -X utf8 master_check_cli.py list
    python -B -X utf8 master_check_cli.py run --out-dir fresh
    python -B -X utf8 master_check_cli.py verify-report --report-dir fresh
    python -B -X utf8 rollback.py --report-dir fresh --dry-run

去掉 --dry-run 实清。已有非空目录仅在校验通过后可用 --force。示范目录为 example。退出码 0 通过、1 检查未通过、2 参数或清单错误。

## 文件回读

|相对路径|字节|SHA-256|
|---|---:|---|
|before.json|90235|3d808a4b5ae29ac123426c7314db2f88a53cef8b51fe4716be8846d5721534dc|
|example/manifest.json|421|c4dba9f47838bfd5eaf35175787fd62b55bc004cac830e513a9507e63fcbe8d4|
|example/master_report.html|2836|bf9c6b0fdb8df7026aeef2a0c08b5235d7c5ffddddbe0c23e0a502bc55cdb227|
|example/master_report.json|338400|2f009ff0fff691dfc065962b19ef9a9b188fbbdbf743321cef7404deb520381d|
|example/master_report.md|1228|b341f779cd9ecd2ea1b199c67d0455d6f294e085746cbc842c7581e0ae27d8bb|
|master_check_cli.py|13122|698859e8ac1c9985e768e37727c80c012aadedbe285cf45344927ac1291aec9e|
|rollback.py|971|df3e3299e80c7b8296bcb9cfe197a52e79619d76ead92d90227928b215c3bd64|
|test_suite_master_check.py|7626|b1af70aa57e00d307b41b416a462944b50615761e83787e71bfa2558d81fbc18|
|worker.py|2744|ce4a2e2f1b4e9383cd96557e1102c00ad19d272a05c1c630d1e3800a22329ad1|
|xlsx_io.py|5132|7e54bd42b76a090d2128d8e8472d71618e905ab69e6672a6bdac0d0407763b1a|

报告本身的回读见 suite_master_check_verification.log。

核验结束。

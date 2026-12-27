# 寒假开跑全军团门禁 · 离线验收

分支 exp/winter100-dev。仅在本包内写入；未提交、未推送。CPython 3.12.14，标准库，禁用字节码和 site。GO 只表示本次离线测试通过，不授权真实采样、付费调用或正式实验。

## 实测

# 寒假开跑 · GO / full

套件 24 · 通过 540/540 · 100.00% · 失败 0 · 错误 0 · 跳过 0 · Socket 0 · API 0 · ¥0.00 · 保护文件 620 · 耗时 ms · 最短 938 / P50 4406 / 最长 88062 / 总计 349859

| 套件 | 通过 | 失败 | 错误 | 跳过 | Socket | 毫秒 | 退出码 |
|---|---|---|---|---|---|---|---|
| answer_blind_kit | 15 | 0 | 0 | 0 | 0 | 15375 | 0 |
| artifact_card_kit | 34 | 0 | 0 | 0 | 0 | 1625 | 0 |
| authoring_qa_kit | 10 | 0 | 0 | 0 | 0 | 2656 | 0 |
| bib_audit_kit | 37 | 0 | 0 | 0 | 0 | 1922 | 0 |
| blind_hint_kit | 11 | 0 | 0 | 0 | 0 | 969 | 0 |
| blind_submission_kit | 35 | 0 | 0 | 0 | 0 | 3172 | 0 |
| budget_sim_kit | 19 | 0 | 0 | 0 | 0 | 4406 | 0 |
| error_casebook_kit | 37 | 0 | 0 | 0 | 0 | 1641 | 0 |
| geo_briefing_kit | 31 | 0 | 0 | 0 | 0 | 9031 | 0 |
| model_adapter_kit | 16 | 0 | 0 | 0 | 0 | 3437 | 0 |
| paper_consistency_kit | 32 | 0 | 0 | 0 | 0 | 5750 | 0 |
| paper_tables_kit | 8 | 0 | 0 | 0 | 0 | 4953 | 0 |
| parent | 33 | 0 | 0 | 0 | 0 | 9766 | 0 |
| platform_citations_kit | 9 | 0 | 0 | 0 | 0 | 1141 | 0 |
| rebuttal_tracker_kit | 31 | 0 | 0 | 0 | 0 | 10515 | 0 |
| release_package_kit | 12 | 0 | 0 | 0 | 0 | 938 | 0 |
| snapshot_archive_kit | 13 | 0 | 0 | 0 | 0 | 8844 | 0 |
| stats_sensitivity_kit | 31 | 0 | 0 | 0 | 0 | 20156 | 0 |
| suite_health_kit | 4 | 0 | 0 | 0 | 0 | 38312 | 0 |
| suite_master_check_kit | 25 | 0 | 0 | 0 | 0 | 28391 | 0 |
| winter_checkpoint_kit | 42 | 0 | 0 | 0 | 0 | 4281 | 0 |
| winter_collab_kit | 14 | 0 | 0 | 0 | 0 | 4063 | 0 |
| winter_ops_runbook_kit | 27 | 0 | 0 | 0 | 0 | 80453 | 0 |
| winter_rehearsal_kit | 14 | 0 | 0 | 0 | 0 | 88062 | 0 |

父目录一行即独立进程在原父目录通过 runpy 执行 verify_p1.py 的 33 项回归，预检也独立通过 33 项。只计各入口最外层 unittest 结果，嵌套测试不重复相加。按名称排序，耗时为墙钟毫秒（含隔离准备及清理）。本包自测 35/35，无失败、错误或跳过。

## 运行方式

在本目录使用 Python 3；相对输出路径以本包为根。示例：

```
python -B -X utf8 -S fleet_cli.py discover
python -B -X utf8 -S fleet_cli.py run-gate --output-dir example/fleet_output
python -B -X utf8 -S fleet_cli.py verify --output-dir example/fleet_output
python -B -X utf8 -S rollback.py --dry-run --output-dir example/fleet_output
python -B -X utf8 -S test_full_fleet_gate.py
```

已有结果时第二条按设计返回 2；仅完整验真后可加 --force。过滤运行（含 --suite-filter synthetic）不授予整军放行，返回 3；verify 单独检查字节一致性，成功返回 0。合成单测实跑，快照耗时固定为 0。真实报告保留实测耗时，重算汇总和两种渲染，不把哈希当签名或执行证明。

## 隔离与失败记录

- 首次探针的导入路径错误属于启动命令问题，修正 sys.path 后重试。预检时并发写入本包触发旧健康检查残留告警，旧演练套件还要求冻结目录。首轮全量 NO_GO：多套测试要求临时目录位于各自包内；第二轮 538/540，旧总检还要求历史注册表（test_list、test_real_only）；还原后单跑 25/25，第三轮 540/540。前两轮 CLI 返回 3，外层预期 0 的断言也随之退出 1。历次结果见日志，未把失败改计为通过。
- 复用 suite_master_check_kit/worker.py：临时目录和嵌套 Python 统一重定向，写边界审计；socket.* 由审计钩子阻断并计数。表格测试复用该包的标准库 xlsx_io 适配层，不等于安装第三方包的兼容性验证。API 0，费用 ¥0.00。仅模拟调用钩子函数检验阻断，不产生真实网络事件。
- 需要包内写入的测试在本包临时树中运行原文件的逐字节副本。winter_rehearsal、winter_ops_runbook 使用各自 baseline.json，suite_master_check 使用 before.json 还原相应版本的目录成员，副本哈希对照本次基线，未改测试或历史预期。当前树另做完整清点和哈希比对。
- Windows 实建链接遇 WinError 1314，使用 is_symlink 模拟，并分别以 st_mode=S_IFDIR、S_IFREG 和重解析属性 1024 检验。拒绝越界、穿越、链接及非受管内容覆盖。HTML 以固定 CSP 和打印样式重渲染比对，无脚本、外链。
- 正式目录 verify=0，重复生成=2，回滚预览前后哈希相同。合成目录预览、实删清空、重建四文件 SHA-256 全同。另测编辑文件和额外二进制文件保留。

## 基线（新增、删除、变更）

```json
{
  "protected": {
    "count": 620,
    "digest": "3dacb0dcf5017b920192e9b943af3cd83c2c907b4fde408cb4420f7848761c32",
    "changes": [
      0,
      0,
      0
    ]
  },
  "parent": {
    "count": 271,
    "digest": "d6ff3f0c61bf1c1739fcc8589b251346400afed69135a218202595ee195ff7b2",
    "changes": [
      0,
      0,
      0
    ]
  }
}
```

无临时目录残留。下表均为相对本包的路径；日志取报告生成前完整回读的截点，报告自身和最终日志指纹由外层回读给出，避免自引用。

|文件|字节|SHA-256|
|---|---:|---|
|baseline.json|109928|504b6f3f2569a048b10d338f3d82eec7f7738cd43f139ae860a282f66d11e059|
|example/fleet_output/fleet_gate_manifest.json|415|5f68060e76cf2aa750a042c4f62d71cf89296da4db255a52a85f102a2e56ad60|
|example/fleet_output/fleet_gate_report.html|3850|73cf23256874523bde35c8823fb6b02363fa15b9cea49d31690b1944dc212a7f|
|example/fleet_output/fleet_gate_report.md|1650|b90de84cb884128d8d90b30ffa4075d5dcad97c280526a9062f3453df98a6c08|
|example/fleet_output/fleet_gate_summary.json|5621|1196c5c5b775d23a793c9d072b25abcf889a6339711c863a383da9d17971ca79|
|example/rollback_demo/fleet_gate_manifest.json|415|4d2f56d543040aca049c1a5ff691c0620eb22c7818d79a261536b730a2347cd2|
|example/rollback_demo/fleet_gate_report.html|1287|cd1e3db4814004efce00fe34b72be96ff350001ce9f338acf1b9414c8b755f87|
|example/rollback_demo/fleet_gate_report.md|367|bc536e3e8a42bfe471979ddc81f04636f812373a565ce45b41492e36340ee0f2|
|example/rollback_demo/fleet_gate_summary.json|1198|0d80a9bfcc3103606ae65901085004083b9c12f0593368fb194da939e0e8ec8c|
|fleet_cli.py|2048|235faa6180eeadffc25212b8600d6c585ccaeb996021c81500d58fcb562d24bf|
|fleet_engine.py|13436|ac846638c76efe1ec91ccf6af68e768309bf9618fc3699e207b7dd7ede62f0ee|
|rollback.py|127|5fd51fae920b4a378fe31a4891c55e79ca209a94bd8d77546bf471207005fc14|
|smoke.py|299|0010368d8f5503f98b34c04b21c08a357249408a80e5cfce4fed20d136f3f74e|
|test_full_fleet_gate.py|6570|d4ca23246ae9555214d0de7552e9ac86cddb61779f63c03b546cad76008056a3|
|trial.log|20902|e8b085eb126473fbf945a536c1021e14d6156462aa7963b418849550a8412a9a|
|full_fleet_gate_verification.log|979585|6d6b14351868366cadeae716b60959d9a072336d61a1ee0dc77a052df722501b|

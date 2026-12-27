# 寒假八包离线验收：通过

分支 exp/winter100-dev，源提交 47f1b019468aa916e3ba074f4d6d15c25c095cef。仅新增 suite_health_kit 下 5 个文件，未提交、未推送。未读取封存测试集。

新增单测 4/4：两种输出均拒绝覆盖（2），合成基线错项 137 被准确定位（1），真实八包总检及临时看板、JSON 回读通过（0）。日志中首张未通过看板是预期负例。

|套件|通过|跳过|失败|秒|退出码|状态|
|---|---:|---:|---:|---:|---:|---|
|verify_p1.py|33|0|0|16.812|0|通过|
|platform_citations_kit/test_citations_kit.py|9|0|0|2.094|0|通过|
|paper_tables_kit/test_paper_tables.py|8|0|0|8.391|0|通过|
|authoring_qa_kit/test_authoring_qa.py|10|0|0|3.609|0|通过|
|winter_collab_kit/test_winter_collab.py|14|0|0|7.938|0|通过|
|model_adapter_kit/test_model_adapter.py|16|0|0|5.812|0|通过|
|snapshot_archive_kit/test_snapshot_archive.py|13|0|0|6.938|0|通过|
|release_package_kit/test_release_package.py|12|0|0|1.125|0|通过|

共 115 项：通过 115，跳过 0，失败 0；socket 事件 0。

保护文件 620/620 前后一致（初始 620）；协议固定指纹：一致

父目录排除本包，74/74 既有文件 SHA-256 不变，8 个子目录清单不变，无临时残留。保护范围为五目录 619 份加协议 1 份。默认回退演练删除副本中三个脚本，协议前后逐字节一致，SHA-256 均为 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。未执行 --apply。

## 复验

在 suite_health_kit 下使用已具备既有套件依赖（含 openpyxl）的 Python 3.12：
- python -B -X utf8 test_suite_health.py
- python -B -X utf8 rollback.py
- python -B run_full_suite_check.py --out-md 看板.md --out-json 摘要.json

输出须为新路径。可用 --baseline-json 指向可信历史摘要中 fingerprints 字段单独保存的 JSON 对象（相对 sandbox 的正斜杠路径 → SHA-256）。本次真实运行使用前后快照，并另与开发前清单逐项核对。P1 在父目录发现测试，其余七包各自在入口目录直接执行。API 0 次，费用 ¥0.00。此为离线自测，不替代独立审查。

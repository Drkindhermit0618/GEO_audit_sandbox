# 寒假长跑断点续传、异常隔离与每日交接账本器｜离线验收

**exp/winter100-dev · SYNTHETIC · 本包自测 42/42，父目录回归 33/33。** 两套测试均无失败、错误或跳过。仅本包新增文件，未提交、未推送。这是实现侧离线自测，不代替独立审查或正式实验放行。

## 每日交接

24 个节点中，完成 4（16.67%），缺失 17，可重试 2，致命失败 1。队列 19 个，允许按账面预算续跑；致命失败须人工处理。两个分片共 11 行：4 个唯一成功、1 个幂等重复、6 行隔离（429、timeout、致命失败、截断、网格外、缺字段各 1），冲突 0。隔离行以 raw_base64 保存含行尾的原字节，source 和 line 定位到原文件及从 1 开始的行号。

|账项|合成金额（元）|
|---|---:|
|上限|971.52|
|已记账：4 × 0.25 + 3 × 0.01|1.03|
|当前余额|970.49|
|预计续跑：19 × 0.35|6.65|
|预计合计|7.68|
|预计结余|963.84|

实际 socket 事件 0，API 调用 0，真实费用 ¥0.00。以上为模拟值，不是供应商账单。异常、网格外和无效费用不推算；可解析且在网格内的失败尝试逐条计费。重复成功按节点、答案和数值费用判等，保留首次完整记录，其他元数据不参与判等。冲突成功另计费但阻断。OK 优先于历史错误；未成功时 FATAL_ERR 优先。counts 的失败数按行，node_counts 按最终节点。已花加预计大于上限或冲突返回 3，等于上限单独标记。输入无效、覆盖冲突、验真不符返回 2。

## 离线复核

在本包目录使用 Python 3.10+ 标准库。网格字段 data_mode、budget_cap_cny、nodes，estimated_cost_cny 可逐节点指定或用网格默认值。四元组为三个非空字符串 qid/model/condition 与非负整数 repeat。分片按文件名排序，行含四元组、status、cost_cny，成功另需字符串 answer。金额推荐十进制字符串。以下命令使用已交付样例；新建报告或队列请换用不存在的目标。

```text
python -B -X utf8 test_winter_checkpoint.py -v
python -B -X utf8 checkpoint_cli.py verify --grid-json example/synthetic_grid.json --logs-dir example/logs --output-dir example/output
python -B -X utf8 rollback.py --output-dir example/output --dry-run
```

- 完整命令、输出及退出码见 winter_checkpoint_verification.log。首轮 38 项中 test_reparse 因 assertRaisesRegex 参数顺序错误发生 1 个错误；修正后 38/38，再增加清单重算篡改、跨日强制更新、输入重叠和实付触顶四项，终轮 42/42。父目录通过 runpy 调用 verify_p1.py，TemporaryDirectory 和 tempdir 均改指本包，仅本进程有效。
- inspect → plan-resume → verify 均为 0；重复生成返回 2；预演不改字节，真实回滚后受管目录为空，再建并验真 7/7 SHA-256 一致。另测手改文件及额外二进制文件哈希不变。--force 只接受清单、文件哈希及目录清点均通过的包。verify 还从源重建，能识别同步重算清单的输出改动。哈希不是数字签名；读写期间应保持目录独占，不保证抵抗并发路径替换或断电原子性。
- 拒绝越界、上级跳转、重叠、链接及重解析点。Windows 创建真实符号链接返回 WinError 1314，改用 is_symlink 模拟（S_IFDIR）；重解析点用 FILE_ATTRIBUTE_REPARSE_POINT 与 S_IFDIR/S_IFREG 模拟，未取得原生链接实测结果。socket 拦截分支以合成事件直接调用钩子、独立计数，不发起连接。HTML 无脚本、外链，CSP 限制默认资源并只放行内联样式，支持打印。
- 对照 baseline.json，保护文件 620 个，父目录原文件 252 个（两组均含协议，不相加）。新增、删除、变化均为 [0, 0, 0]。包内目录仅 example、example/logs、example/output。没有临时目录。未使用真实实验数据。

## 包内文件及完整回读

以下为相对路径、UTF-8 文件字节数与 SHA-256。报告自身的最终哈希见日志；日志列为写入末尾回读记录前的快照，避免递归自校验。两者均已按完整字节回读，最终摘要由验收命令输出。

|相对路径|字节|SHA-256|
|---|---:|---|
|baseline.json|107141|84d768a310664ec1eae0b91e461af7fc3de54510a633865d594ab95fe562efb4|
|checkpoint_cli.py|3110|27ad5992e9fd900661237b1ba902e6458e29e9f164481c83fb694c9efa702e2a|
|checkpoint_engine.py|10981|63137c641360b311d073ad3e15acb2da775fb3b7ac99d416eb50519991f48e67|
|example/inspect.json|1290|403347f915aca5c80eb9113eb17cc585cda83b39940e28ce638436cf93d30587|
|example/inspect.md|811|5b334586ec51b770137398880e6335becac7b5666117b430722870c2406674ad|
|example/logs/day1.jsonl|659|7851dc73f8c133687b9774324a09956839180937fe4d6978bb990515e87bc75a|
|example/logs/day2.jsonl|567|cc18f317f69063de59319d5cd19c021a97b87e33b2d58061bebabfabfbe5ff1e|
|example/output/checkpoint_manifest.json|913|86d660f11bbf326f6b10a6178095152370a7159c17d604f07d1ae7498fe3eba5|
|example/output/handoff_report.html|1786|c497872926eeada2bb5f989e391df48d4be9ee5b5b79ae5160b5f749892cb5a5|
|example/output/handoff_report.md|811|5b334586ec51b770137398880e6335becac7b5666117b430722870c2406674ad|
|example/output/handoff_summary.json|1290|403347f915aca5c80eb9113eb17cc585cda83b39940e28ce638436cf93d30587|
|example/output/merged_clean.jsonl|532|245af769e3ebffaaaa1c85db468cbf7fe62e934641c165ee85ce1e86f2da5b95|
|example/output/quarantine.jsonl|1333|412087753d96589d446f9c7ffe0ccd51ee83f1f9a39840434ced0bfe7d38241a|
|example/output/resume_queue.jsonl|2387|1bc0c685e0d32d06d6eec1d72f6fda09fccc53e68e76d9b9f950a271b8f48624|
|example/synthetic_grid.json|1386|f30986456d1bee0c217791ffd59b3cf0b6941f4eea6c39e003db6533fc8c03cd|
|rollback.py|197|02832fd438d61d0a682b5079a1d0f3459ccd37fb1608a3af80a6fb06af89f5eb|
|test_winter_checkpoint.py|10527|0d1d5137c15084f4a67a619023814d380bcd952bafd24fc6b4f8decc4db33bb4|
|winter_checkpoint_verification.log|48481|d87e843b5133e5a83c442cb28a5a4e8429181116d7f2a0e9840e5acb99aa7389|

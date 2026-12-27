# Winter100 离线验收｜合成数据

分支 exp/winter100-dev，HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef。指定目录原为未跟踪，未暂存或提交。只读开发池哈希，不接触独立测试集。Python 3.12.14 标准库；未选用外部提供商，实际 API 0 次，¥0.00。

## 验收结论
本目录 12/12 通过，套件 3.023 s，socket.* 事件 0。复跑：在本目录执行 python -B -X utf8 -m unittest -v test_prereg_stats。100 题合成节点经 runner.score 汇总及推断耗时 2.400598 s，seed=20270103，主模型三项各翻号 99,999 次、整题重抽 10,000 次。外模和四领域只描述；descriptive.domain 下各域 answers 的 rates.right/wrong 和 grades 的 grade_agreement 分列。配额不齐、缺节点不出确认结论。模拟信号不代表实际效应。

模板 UTF-8-SIG，32 列，W001–W100，四域各 25，ABCD/ABCD/CBAD，其余空白。非法领域、配比、空行和缺列均拦截。两题合成 CSV 两种编码均经转换和独立体检入口，含引号、换行和空白的字段往返一致，临时目录已清理。未启动 Excel。正式预算 9,600 次/模，双模 19,200；路线 B 约 ¥17.10–94.08，预占 ¥971.52，默认闸门 1000/1000。

## 历史保护
沿用旧日志顺序，串联小写 SHA-256 再取 SHA-256。
- 214 项原值 1e54e1c704f485b250780118a3f9becc3bf011aed9c3239f8637561a2f017ca7，现值 c3ac4108fa74981d19e67d33e9daa3aeb1afb7a8a7f10c7e436a8bc69090abe2。
- 排除 mock_fixture.json 后 213 项前后均为 1a051e92ec9fc404c25c20890173674b3cab36957fdc5d5056496cabe55d80af。去掉两个新增 domain 后 mock 对象与备份相等。
- git status -uno 仅覆盖已跟踪文件，不能代替上述核验。winter100.diff 为源码、协议、夹具及工具差异。python -B restore100.py 已在临时目录验证 before100.zip 中 8 个原件逐字节相同；加 --apply 会覆盖原件（含旧日志），不删除新增文件。

环境问题：系统 Python 别名不可用，早期路径转义及 Select-String 参数有误；更正后用本机运行时执行，原输出保留。未运行全仓测试、正式题本或付费流程。待负责人核定来源、双签、价格与封存；本次仅工程自测，不代替独立放行。

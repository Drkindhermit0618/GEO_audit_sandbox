# 合成双盲仲裁台｜离线验收

SYNTHETIC_REHEARSAL / BLIND_ARBITRATION_AUDIT

A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026；270 条分层双盲为寒假计划流程，当前仅使用合成双盲样例演练，不含真实人工标注结果。

分支 exp/winter100-dev，基线 5a874e2。只对合成样例作工程验收，非独立审查放行。

两组各 270 条、3 个占位组。整体及每组 κ、名义 α 均须 ≥0.80；无定义也暂停。

- PASS_ARBITRATED：一致率 93.3333%，κ 0.916667，α 0.916820；仲裁单 18 条。

- PAUSE_RELABEL：一致率 0.0000%，κ -0.250000，α -0.247685；仲裁单 0 条。

采纳计数 {'annotator_a': 7, 'annotator_b': 7, 'neither': 4}。双非 U 新判 U / 全部分歧 = 4/18；全部终判 U 占分歧 44.44%。

仅分发 packet.md；summary 含内部诊断与合成金表。矩阵行/列依次为两份输入，顺序 ABCDU。字典序隐藏来源，不保证消除位置偏差。

接口 sample() 示范两份列表、独立角色锁及回填；audit(*args) 核验，adjudicate(*args, answers) 重验。锁应独立保管，非身份签名。哈希用 encode 的排序紧凑 UTF-8 JSON 加 LF；清单自哈希排除自身字段。

单测 75/75，父级隔离回归 33/33，均无跳过。追加/缺件 × 强制构建、核验、预回滚、回滚 40/40 拒绝且不改文件。重复构建退出 2；合法强制构建重算一致不重写。预回滚保留，回滚保留旁件，重建 5/5 同字节同哈希。

hardlink REAL；symlink WinError 1314 SIMULATED。临时目录已清理，零 pyc；socket_events=0、api_calls=0、¥0.00。

保护 620、父级 477；开发前→验收前、验收前→后、开发前→后删除/新增/变化均 [0,0,0]。

PowerShell：设置 $env:PYTHONHASHSEED="0"；本目录 CPython 3.12 -B -X utf8 后接 acceptance.py、cli.py build [--force]、cli.py verify 或 rollback.py [--dry-run]。

沙箱首轮 os.link 报 WinError 5，原始异常保留在日志；上述链接结论来自后续重跑。

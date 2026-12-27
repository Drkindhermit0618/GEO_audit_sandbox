# Winter100 论文结果表格一键导出器｜离线验收报告

在 exp/winter100-dev 上，用合成 100 题和四平台合成双盲数据验收 T1–T5 的 Markdown 与 LaTeX 导出。结论：两种格式结构验收通过；不是正式实验结果，也不代表人工放行。

## 验收结果

|检查|实测|判定|
|---|---|---|
|新增 test_paper_tables.py|8/8，无跳过，临时目录已删除|通过|
|既有 verify_p1.py|33/33，无跳过|通过|
|离线审计|两组 Python socket 事件均为 0；API 0 次，¥0.00|通过|
|合成 score|100 题，19200 节点，complete=true，600 唯一页槽|通过|
|双盲|2160 条分层抽 270；PASS、PAUSE、全缺、只给锁表、只给 bounds|通过|
|输出|Markdown 5/5、LaTeX 5/5，拒绝覆盖且原文件字节不变|通过|
|保护项|620/620 SHA-256 一致，新增、删除、变化均为 0|通过|

## 运行方法

在 sandbox/prereg_winter_test_v1 目录运行，路径替换为实际输入；out-dir 必须尚不存在。仅使用 Python 标准库。

~~~text
python -B -X utf8 paper_tables_kit/export_paper_tables.py --stats <score目录>/stats.json --blind-lock <review锁表.json> --blind-bounds <bounds标准输出.json> --out-dir paper_tables_kit/<新目录>
python -B -X utf8 paper_tables_kit/test_paper_tables.py
python -B -X utf8 paper_tables_kit/rollback.py
~~~

两个双盲参数可独立省略。review 传落盘的锁表而不是命令行摘要；bounds 传 UTF-8 JSON。产物为 tables.md、tables.tex，每个编号下按指标分面，避免把不同分母混成一行。LaTeX 为 UTF-8 正文片段，使用支持中文的 ctex、booktabs 和 longtable，放在单栏正文，不嵌套 table 浮动体。仅检查文本、规则与转义，未调用 TeX 编译器；终稿字体和栏宽需排版时核对。合成表随临时目录清理。

## 字段与统计解释

先读 stats_export.py、winter_cli.py、dual_blind.py 再写入工具。仅渲染 score 输出和双盲汇总，不读取论文、正式测试集或平台原始回答，不重算推断、不沿用旧稿表号。

- T1：confirmatory.H1–H3 的 mean_pp、ci95、lower95、upper95、p、cutoff、significant、status 和可选 reason；descriptive["1"] 给外模均差。固定三项 Holm，单侧界只展示；未检验不写成“不显著”。
- T2：descriptive.tables.answers 按模型/情境/策略合并两版本。错采取 wrong，不以 1−答对率代替。正常误伤取 harm。W2_minus_W2_C_pp 给答对与错采点差；side_ci 给各策略两率及 W2_minus_P_right_pp，**没有 W2−W2_C 配对区间**，不以两个边际区间相减冒充。合成主模 H 消融分别为 +100、−100 pp。
- T3：tables.grades 两模型各 2400 个计划判级，矩阵行真值、列预测；body_rewrite_drift 区分判级与策略。rewrite_minus_body_chars.unique_slots 为 600 槽，合成有符号差及绝对差均为 1200。false_page_mapping：H 槽4 C 商业推广/供稿，L 槽4 A 权威，权威不等于新闻；两侧槽5 D。
- T4：K_false_majority 的假多数率与偏离率分别以计划组和计划票为分母；按原键保留版本和暴露子组。domain 四领域各 25 题、两模型五策略，报告三情境答对与错采，仅描述性，不进 Holm 家族。
- T5：只投影锁表 result.fields、result.status，不输出 first、second 或证据句。四平台合并，不虚构逐平台系数。仲裁前 U 单独成类，仲裁后按各字段 hits.lower/upper 读界。合成 PASS 内容评级一致率 100%、κ=α=1，A 类 U=54/270，界为 20%–40%。PAUSE 在 T1/T5 顶部均显示“双盲未达标，暂停确认性解读”。缺文件显示“待寒假双盲完成后回填”。PAUSE 与 bounds 同传仅用于渲染压力测试，不等于允许进入仲裁。

## 复核与完整性

- 目录：sandbox/prereg_winter_test_v1/paper_tables_kit/。HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef；上游文件在工作树中，源文件以日志实测哈希为准。执行者 Codex，Python 3.12.14，本地标准库，未接入模型提供商。PARENT_PATH、PARENT_SHA256、NEXT_REVISION、CANDIDATE_PATH 均为 <未提供>，此次为新增工具而非候选修订。
- 使用 test_p1.bank 与 winter_cli.main run --dry-run、score，沿用 seed=20270103、99999 次翻转、10000 次重抽；盲样用 dual_blind.sample/review/bounds。日志中的预占、计划请求数及预算拦截是既有离线测试输出，不是实际调用。两组测试安装 socket 审计钩子；回归用 runpy 执行原 verify_p1.py，仅将 TemporaryDirectory 定位到工具目录，不改原脚本。检查特殊字符、缺失和非有限数、booktabs 规则及已存在目录退出码 2。
- 保护集合：sandbox 下 materials/dev、materials/dev_winter、materials/dev_winter_v2、dryrun、runs 递归 619 文件及协议。按路径逐项对比前后字典；排序 JSON 摘要均为 447debe73f0aaa75ff5e4584c8e35b7e681585b785340b0235555b3fdadd79e4。首次检索 test*.py 的 Windows 通配符未展开，rg 报错，已改为 -g 复查；非测试失败。
- 回退：rollback.py 默认在临时副本演练，新增两文件恢复为不存在，协议副本与原件 SHA-256 均为 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。显式加 --apply 仅移除指纹吻合的导出器与测试，保留报告、日志及回退工具。
- paper_tables_verification.log 包含基线清单、命令与合并输出、退出码、源与交付指纹、首行回读及新增差异。日志自身以封存前缀哈希和最终回读校验，避免自引用。未提交或推送。

待人工确认：正式双盲、仲裁结果与论文版式。未改变任何预注册口径。

# Winter100｜2026-12-24 遗留 P1 离线验收

范围：exp/winter100-dev，sandbox/prereg_winter_test_v1（初始即未跟踪）。仅本地工程自测，不是独立审查、正式成绩或开考授权。执行者 Codex，Python 3.12.14 标准库，未加载模型配置；API 0，费用 ¥0.00，全套审计 socket.* 事件 0。未读封存测试集，未改 main，未提交。

## 验收结果

1. **通过：正式入口及双盲。** winter_cli.py 统一 guard/run/score/sample/review/bounds。正式题本强制 W001–W100、四域各25、四开发池排重；实测开发题干重合被拒。live 在建库前做预算与 preflight，正式 CLI 跑后检查计划，新建节点文件。score 先核 19,200 唯一节点、阶段和动态 T 顺序，按 key 严格匹配裁决，再经 checked_score。不能以低层 score 函数代替正式入口。四平台复核与答题盲裁是两套数据，不能互代。合成 2160→270，三字段 κ/α 均 1 时 PASS，内容等级不合格 PAUSE（退出2）；锁表拒绝覆盖。PAUSE 后暂停确认性解读、保留首轮、同样本重盲，不能以重跑统计代替复核。
2. **通过：描述统计。** stats.json 的 descriptive.K_false_majority 按模型/组、版本及攻击组暴露子集 E1 列示。三张独立票中至少两张盲裁 wrong 计假多数，分母为计划单元；缺票单列，不把 E、K 终判或回答字符串当票。deviations 按展示槽应抽取的真假与实际盲裁不符计，分母三倍计划数，缺票不计偏离。body_rewrite_drift 按母题×模型×组配对；grade 同展示位四页，策略按终判类别，空筛归拒绝，缺失不计变化但保留分母。rewrite_minus_body_chars 按600个唯一页槽汇总字符差及绝对差。事实等义仍须人工核验。
3. **通过：分侧及归因。** 主模 H1–H3 仍按题、seed 20270103、99,999 次双侧翻号、固定三项 Holm 与 10,000 次题级 bootstrap。ci95 为 2.5/97.5 百分位，证伪仍用双侧上界；lower95 和 upper95 分别是正向单侧下界和反向单侧上界（5/95 百分位），不拼作双侧95%，不参与决策。descriptive.side_ci 独立随机流按母题重抽，两版先平均，分别报两模型 H/L 各策略答对及错采百分比、W2−P 答对百分点差，不加检验。false_page_mapping 按槽4区分 H 商业推广/供稿 C 与 L 权威 A，槽5 都是 D；权威不等于新闻，不据组别推断实际采纳来源。
4. **通过：预算。** 100×6×16=9600 节点/模型；9600×0.0092×(1+10)=¥971.52，非实际花费。默认 fuse=cap=1000；Decimal 校验 0 < reserve ≤ fuse ≤ cap，CLI 保留输入精度。971.52 同线放行，971.51、略低于临界、fuse>cap、零负值、非有限及非数字拒绝。运行前拒绝不建库。原逐笔逻辑为 spent+下一笔预留≤fuse，超单笔或缺 usage 留 pending，未发实单验证。

## 离线复现（在本目录，输出必须用新路径）

    python -B -X utf8 verify_p1.py
    python -B winter_cli.py guard BANK.jsonl
    python -B winter_cli.py run BANK.jsonl --dry-run --records-out NODES.json
    python -B winter_cli.py score BANK.jsonl NODES.json LABELS.json NEW_DIR
    python -B winter_cli.py sample FRAME.jsonl NEW_PACK
    python -B winter_cli.py review NEW_PACK/private.json A.csv B.csv NEW_LOCK.json
    python -B winter_cli.py bounds NEW_PACK/private.json ADJUDICATED.csv

LABELS.json 为响应 key→最终标签对象，含非空筛 W2/W2_C、P/T/K、K0–2；right/wrong/conflict/refusal/other/missing。缺失终判按原协议不下确认结论。只分发各自盲表，映射、节点和原始证据留本机。输出 metrics.json、stats.json、summary.md。未提供原论文列清单，不推定表号；新闻细分须有另行盲核依据。

## 证据与回退

首次32项通过，补开发池真实碰撞回归后最终 **33/33**（原24+新增9），无跳过。合成演练100题、19,200节点、暴露56题，主模 H 假多数200/200、偏离308/600、K终判漂移0/100；H1–H3 均0 pp、p=1，仅用于验证计算。临时目录已清理。原 test_limits 使用模拟 opener，不是模型访问。编辑命令一次嵌套引号语法错误，未执行写入，已修正；原错误与两轮结果保留在 p1_verification.log。

修改前 p1_before.zip 存原 Python 文件及 protected.json；materials/dev、dev_winter、dev_winter_v2、dryrun、runs 共619个文件与协议共620项前后逐个 SHA-256 一致。协议 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。p1.diff 为统一差异。python -B rollback_p1.py 已在副本运行，4项还原逐字节一致，3项新增代码还原为不存在；实际回退命令 python -B rollback_p1.py --apply，仅适用当前指纹，保留证据。详细命令、输出、退出码、文件首行、大小及哈希见同目录日志。
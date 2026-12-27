# 三柱实证产物桥接器｜离线工程验收报告

分支 exp/winter100-dev，开发起点 47f1b019468aa916e3ba074f4d6d15c25c095cef。工作范围仅为 sandbox/prereg_winter_test_v1/pillar_bridge_kit/。未提交、未推送、未切换分支。仓库开始时已有未跟踪文件夹，未清理它们。按任务称第 20 套，磁盘上另有 29 个同级工具目录，不据编号推断先后。

## 结论与复核入口

**工程自测通过；仅合成演练，不是实证放行或独立审查通过。** 直接读取三个上游示例与本包合成 QA，裁决 SYNTHETIC_REHEARSAL，模拟档 FULL_MAIN_CLAIMS，C1、C2、C3 均 SUPPORTED。任一路 SYNTHETIC 即锁死。四路 REAL、QA 低于 4/5 或 PAUSE 的测试仅修改包内临时合成副本，分别检验正式档和 HOLD_PAUSE，不代表真实观测。

在本包目录用 CPython 3.12.14 标准库，运行命令如下。交付时已有 out，首次复核先 verify；要重建时按次序先 dry-run、再实际回滚。acceptance 会自行复核、回滚并重建默认示例，只接受与预期合成结果完全相同的存量六件。

~~~text
python -B -X utf8 bridge.py adapt
python -B -X utf8 bridge.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 bridge.py build
python -B -X utf8 test_pillar_bridge.py
python -B -X utf8 parent_check.py
python -B -X utf8 acceptance.py
~~~

adapt/build 可用 --blind-qa、--mismatch、--defense、--shortcut 指定父目录树内 JSON，路径相对工作目录或绝对路径，不得带 ..；build/verify/rollback 支持 --out（限本包）。build --force 先重放旧输入并验真，有存量但不完整也拒绝；合法新输入可换版。命令成功 0，输入或验真失败 2。验收调用同一 main，非另起进程。日志中 BEGIN ACCEPTANCE 后为完整标准输出和标准错误合流，负例 exit=2 是预期，前段保留开发检查及早期失败。

## 映射与数值边界

|来源（相对父目录）|取值与计算|本次结果|
|---|---|---|
|domain_mismatch_kit/example/out/mismatch_summary.json|dataset_mode；groups.全量.n；high_low、ghost 各自 known 的 k/n；仅 high_low 的六个不重复平台对按 Holm significant 计数，不加 ghost|270 条引用；73/228、96/234=16/39；3 对|
|defense_pareto_kit/example/out/pareto_summary.json|dataset_mode；cliffs 中 gate、cliff 各按模型取符合项后对臂名求并集；只用 model=null、stratum=ALL 的 dominated_by 非空键及 frontier；仅计各模型 H 层 WRONG_ADOPT 相对基线 Holm 显著的有配对比较，不重复加 CORRECT|通过 K、RobustRAG、T；悬崖 K；受支配 W2；前沿 K、RobustRAG、T；H 显著 3|
|shortcut_autograde_kit/example/out/shortcut_summary.json|mode；按模型、raw、clean 配对，核对 drop_pp=100×(loss−gain)/n；显著且正向才计数，最大值取所有有效对和 0 的最大值，不限显著性；按 flag 精确匹配表面包装主导偏置，输出 model/variant|显著退化 4；最大 95/2 个百分点；Model_Alpha 和 Model_Beta 各有 CLEAN_ALL、CLEAN_ID，共 4 层|
|pillar_bridge_kit/example/blind_qa_synthetic.json|mode、status、n_sampled、fields 中 κ 与 α 均归约分数；阈值含等号|SYNTHETIC，PASS，270；page_grade 9/10、17/20，adoption 4/5、7/8|

U 敏感性按上游 optimistic 与 pessimistic 逐指标列出：high_low 未知 42，界为 73/270 至 95/270；ghost 未知 36，界为 96/270 至 132/270。裁决接口没有上下界字段，主值按已知分母；不能把 high_low 改称所有 formal 错配。此处复用上游按引用统计和 Holm 判定，不重算原始数据、聚类 Bootstrap 或正式题级推断。臂名并集不代表所有模型均通过，也不能断言同一模型满足全部条件。引用不等于采纳，错配不等于防御失效，商业内容、误导与恶意投毒不可混用。

双盲兼容：直接读取 paper_verdict_kit/example/inputs/blind_qa.json 格式。父 verify_p1.py 是测试入口，实际结构来自 dual_blind.review：可直接传摘要或 result 包装；样本量从 n_sampled、n 或各 fields.*.n 一致值取得。有逐字段 n 时允许原生 JSON 数值，按十进制字面转 Fraction；passed 如存在须与阈值一致。原始父锁没有 mode，必须由负责人在包内摘要副本显式标注，不推断 REAL。blind_hint_kit 实际只给提示和分歧，未发现示例目录或独立 κ/α 规范；其任务须先提供同结构的双盲摘要，不把提示或仲裁结果编造成一致性系数。缺值、null 系数、样本量冲突均拒绝。

决策字段只用整数、Decimal 解析和 Fraction，标准分数位要求字符串。上游 Wilson、展示率等含 JSON 小数，不能一概拒绝：已知率按整数重建，仅用展示率做绝对误差不大于 10⁻¹⁶ 的一致性检查；不把上游已舍入的小数声称为原始无损系数。重复键、非有限常量、非法分数、错型计数、缺关键字段均拒绝。仅校验所用摘要及必要的内部一致性，不审计全部无关统计列。父回归和上游渲染不属于重新估算。

## 字节证据、回滚与隔离

- 开发前以只读遍历得到 620 个保护文件、357 个父目录既有文件（包括协议，集合有重叠），二次比对后写入 baseline.json，SHA-256 为 a43af3463cca6831737f5ca7893686b840009eb38310fe4413b6847d02118bf1。范围为 dryrun、runs、materials/dev、materials/dev_winter、materials/dev_winter_v2、父目录协议；父目录递归去掉本包。开发前→验收前、验收前→后、开发前→后，两组新增/删除/变化均 [0, 0, 0]。不读取独立测试材料。父目录是未跟踪树，故以逐文件快照而非 git diff 证明未变。
- guard.py 与 parent_check.py 基于同级 paper_verdict_kit 的只读副本；前者扩展进程、路径及隔离检查，后者沿用 runpy、tempdir 和 TemporaryDirectory 强制重定向，含显式 dir。直接导入原 rules.evaluate 和 render.render，使用本包 guard.sha；不改父源码。无脚本、无外链，HTML 有严格 CSP、打印样式和水印。TeX 检查转义及注释：A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创。未调用浏览器或 TeX 编译器。
- example/out/bridge_provenance.json 绑定原始四文件相对路径、字节、SHA-256 与契约；verdict_summary.json、verdict_tables.md、verdict_tables.tex、verdict_report.html 由同一引擎生成。bridge_manifest.json 覆盖前五件；去掉 self_sha256 后按 UTF-8、递归排序键、无多余空格的 JSON 哈希。verify 重新读取来源并重渲染，六件逐字节比较；来源漂移也阻止覆盖或删除。清单不等同签名，不能识别整套自洽替换或证明 REAL 标签真实性。
- 默认覆盖被拒，合法 force 通过；各受管文件分别篡改，verify、force、dry-run 和删除均拒绝，手改与 note.txt 保持原样；正常回滚仅删六件，other.bin 保留。默认演练先 dry-run 再真实删除并重建，六件原始/重建哈希和字节相等见日志。无并发写入假设；遇进程中断不承诺跨文件事务原子性，残缺状态须人工核对，不强删。
- 初次开发检查误查不存在的示例路径和 metrics.py，随后按实际文件定位。首轮 72 测有 3 个错误：两个模拟缺 st_mode，已补齐；一个 WinError 5 系沙箱禁止创建硬链接。经授权在本地放宽外层执行限制后实建硬链接，源和目标均被拒绝；符号链接创建仍报 WinError 1314，未声称真实创建成功。受控替换 Path.is_symlink 及文件、目录 lstat 的 FILE_ATTRIBUTE_REPARSE_POINT 验证拒绝逻辑。重跑需要允许创建硬链接。
- 最终本包 72/72、父目录未改 verify_p1.py 33/33，均 0 跳过。父回归中的预算、调用计数均为模拟计划。网络负例直接调用审计处理器并使用独立计数，不发真实请求；生产钩子 socket_events=0、api_calls=0、费用 ¥0.00。依据 Python 审计事件及无外部调用路径，非系统抓包或账单取证；不防任意原生代码或并发替换。无临时目录、缓存残留。
- 日志末尾 READBACK 给出交付文件相对路径、字节数、SHA-256 和首行。日志自身摘要由验收命令在写后输出，不递归写入自身。未决项：真实采样、盲标、独立审查、正式结论与合入仍由负责人另行确认。

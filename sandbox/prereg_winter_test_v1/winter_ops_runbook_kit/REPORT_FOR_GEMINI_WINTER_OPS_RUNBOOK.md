# Winter100 正式执行指挥台｜工程验收报告

本包提供只读进度体检、分阶段操作手账和付费前离线安检。验收只用了临时合成材料，不是正式实验结果，也不是实跑或合入授权。

## 验收结论

- 分支 exp/winter100-dev。只新增 sandbox/prereg_winter_test_v1/winter_ops_runbook_kit/，未提交、推送或操作 main，未读取封存独立测试集。
- 写前用 suite_health_kit/run_full_suite_check.py 的 protected() 记录协议与五个保护池，用 inventory() 记录父目录既有普通文件。两组分别为 620 和 113 项（协议有交集，不能相加）。完工按相对路径和 SHA-256 重扫，分别新增 0、删除 0、变化 0。baseline.json 固定此次快照，不以本包加入前的演练包总清单代替。
- Windows CPython 3.12.14，零安装；本包最终 27/27，父 verify_p1.py 最终 33/33，均无失败、无跳过。审计钩子拒绝 socket.*，事件 0、API 0、实付 ¥0.00。子命令与真实入口的输出、退出码见同目录 winter_ops_runbook_verification.log。
- 首次 25 项中有 1 项断言失败：破坏总基线指纹同时影响套件、合表和引用验证，并非仅第一关。现分开模拟保护池漂移和总基线损坏；后者在载入既有校验代码前即阻断。初次失败保留在日志中。
- 创建目录符号链接返回 WinError 1314，未创建成功；按要求用受控 Path.is_symlink 验证退出 2。另模拟重解析点属性，确认拒绝。干跑和实清在独立副本执行，改动版手账保留，目录保留，清单撤销。原始与清理后副本文件 SHA-256 均为 6ba353b57da0673c86b08d3535140532542a59d4bea29b19edf920bed13a79ce。
- 合成穿行确实执行了 A 档 23 条套件步骤和 B 档另外两条不同步骤。包含 2,160 条引用、270 条双评、5×20 题、100 份快照、19,200 个模拟节点、9,600 条合成复核、计分、双格式论文五表和严格扫描。测试中的合成回答只用于验证下游接口，不证明模型来源或人工独立性。

## 操作方法

在本包目录打开 PowerShell，准备全新的独立目录 work。报告目录均与 work 平级。脚本路径由生成时的 Python 和仓库绝对位置确定，迁移后重新生成。只在本机保管手账，不上传工作区。

```powershell
python -B -X utf8 runbook_cli.py status --workspace work --out-dir progress
python -B -X utf8 runbook_cli.py plan --stage all --workspace work --out-dir bookA --plan-tier A
python -B -X utf8 runbook_cli.py plan --stage 3 --workspace work --out-dir bookB --plan-tier B
python -B -X utf8 runbook_cli.py preflight --workspace work --out-dir flight
python -B -X utf8 rollback.py --out-dir bookB --dry-run
python -B -X utf8 rollback.py --out-dir bookB
```

status.json 和 status.md 按顺序列出 13 个检查点。DONE 表示相应本地证据满足脚本条件，READY 表示下一项待做或返工，BLOCKED 表示先完成前序。它不是来源认证或全文人工复核。plan 输出 runbook.json、runbook.md、runbook.html；HTML 可断网打印。每步独立执行，非零即停，勿把手账当批处理脚本。

|阶段|人工交接与机器核对|
|---|---|
|1 引用|按引用模板的 11 列准备 refs.csv；转换后分层抽样，分别分发 blind/A.csv、blind/B.csv，不分发 private.json。原始盲表留空，独立填写副本至工作区根部 A.csv、B.csv。锁表后裁定，final.csv 必须含完整 270 行，不能用分歧表替代。引用不等于采纳。|
|2 出题|拆分仓库模板至 parts，五人各 20 题，保持文件名与固定列。快照按题号放入 snap，回填摘要前留好日期、条款和两位复核者。核对 merged.csv、filled.csv、bank.jsonl、qa.json 和实际快照。|
|3 预算与盲裁|标准档 100 题，零重试、外模倍率 10、输出上限 512。重算预占 ¥971.52，要求预占不高于熔断线，熔断线不高于预算，预算不高于 ¥1000；预算模拟器提示降级也不放行。应急档仅预演 60 题成本，保留原 100 题底稿与 270 双盲，不能冒充正式结果。|
|4 论文|用 score、引用锁与上下界生成 public 两表文件。另备 draft.md；检查稿件及数表一致性，扫描范围仅 public。复核通过后人工封存，命令不发布。|

## 安检与边界

preflight 的 0 仅代表本地工程前序条件就绪，不触发真实联网调用。逐关核对保护清单与既有套件、题本快照、预算、引用双盲锁与泄密风险、实跑位置污染。红灯退出 1，preflight.json 与 preflight.md 给出修复方向和生成修复手账的命令。报告路径不合法或非空默认退出 2；--force 只接受同类清单、精确文件集合且哈希全符的目录。清单不是数字签名，不接受外来不可信报告目录。

steps.py 是参数白名单启动器，不接受任意脚本或实跑参数。上游引用与拆表脚本顶层导入 openpyxl；仅在内存跳过 Excel 专用导入和异常分支，执行原 CSV 逻辑，不支持 XLSX。预算和回答盲审入口原本要求写在各自包内，启动器仅在进程中把运行输出根定到工作区。bounds 的标准输出排他保存为 bounds.json。仅给真实接受 --out-dir 的入口传该参数，其余采用原生输出参数。保护检查复用 suite_health 的只读函数，不执行会建临时目录的总检或演练命令。

demo.json 是内存库演练，不能代替正式 nodes.json。付费前不得已有正式节点、回答目录、旧账本或下游产物。真实双模型运行是人工停点；须负责人另核定授权、模型与厂商、价格及供应侧硬限额。真实双盲独立性、快照语义和公开内容均须人工复核。B 档如需改变样本量，先修订并批准研究方案。

## 复验

```powershell
python -B -X utf8 test_winter_ops_runbook.py
python -B -X utf8 verify.py
python -B -X utf8 verify.py regress
```

第二条带日志复跑第一条。第三条在子进程运行父目录原版 verify_p1.py；同时重定向 TEMP、TMP、TMPDIR 和测试显式指定的 TemporaryDirectory(dir=...) 到本包临时目录。运行后目录不存在。复验会追加日志，不会改写写前基线。

## 文件指纹

相对本包。报告与日志为证据文件，报告自身指纹记录在日志末尾。

|文件|字节|SHA-256|
|---|---:|---|
|baseline.json|85603|`ddb9e3a9da99573a203c464df17683b65fadfad950273e0d36b10003d5318f73`|
|checks.py|8668|`320e753f4cb478e49f8699142317c10d0be471dbab3f254db176653c2324369b`|
|rollback.py|987|`313af71fba7eaff727565eb72a872955ce77d4d6c68e7d74c04c3e00f719021e`|
|runbook_cli.py|6912|`ccd41a01d62c01f15bbf91954e234991fac7de2c37ad1bd21b15b89a042432b7`|
|safety.py|4750|`665d87d1f8182c64b91e1ce27562c2b8275f4dde0802394722d01468d4c7725a`|
|steps.py|6206|`a8e54805193ea80c7bace2f0be9c47c03faf2e9b1e55188f1b6c538f415f0319`|
|test_winter_ops_runbook.py|11815|`3bb10378cab4174952abf46cb546299f4b2135689608d5780ea33af120ec1092`|
|verify.py|2478|`cdc237e1d84d6951ef24185df07297bcd58d0e582e80d6e89fe5596ae05e80a6`|

**验收记录结束。**

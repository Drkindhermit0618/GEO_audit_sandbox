# 探索性稳健性附录（不替代主方案预注册检定）

分支 exp/winter100-dev。仅使用合成数据；未开封、未读取真实独立测试集。执行者 Codex / OpenAI，本机 Python 3 标准库，无外部模型服务。以下是工程验收，不是研究结论。

## 验收记录

- 本包 31/31，父目录 verify_p1.py 33/33，均零失败、零跳过。所有 Python 入口安装 sys.addaudithook；socket.* 事件 0，API 0，费用 ¥0.00。主链路 dry-run 输出的预算是估算，不是支出。
- 由 test_p1.bank 生成 100 道合成母题，winter_cli.main 真实执行 run --dry-run 生成 19200 节点，再执行 score 生成 stats.json、metrics.json。三命令消费同一组文件；synthetic_examples 内三套 JSON、Markdown、LaTeX 和清单仅供检查格式，双盲界也是合成值。
- 写前 baseline.json 使用 suite_health_kit 的 protected() 与 inventory()，写后逐路径比对。620/620 保护文件相同；排除本包后父树 123 个文件、15 个目录相同；两组新增、删除、变更均为 0。协议 SHA-256：4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。
- 首轮 31 项中 1 错误、1 失败：零暴露留一子集的空位移误入绝对值运算；翻转用例预期遗漏并列最大波动批次。分别修复计算和测试预期，保留首轮原始记录。父回归在进程内重定向显式 TemporaryDirectory(dir=...) 和默认临时根，不修改父文件；清理后临时根不存在。
- Windows 创建链接返回 WinError 1314，未成功创建真实链接；用限定目标路径的 Path.is_symlink 模拟拦截，验证退出码 2。重解析点另检查 lstat 属性位 1024。未验证真实链接或并发替换路径的场景。
- 三套独立副本均执行 rollback 预览与实清，人工笔记清理前后 SHA-256 相同；另测改写生成的 Markdown 后保留该文件。清单不作为防伪签名；只在本地独占目录使用。
- stats_sensitivity_verification.log 载有命令、合并输出、退出状态、各文件相对路径、首行、字节数和 SHA-256。未提交或推送。

## 复现

在本包目录执行以下 PowerShell 命令。输入示例约定为本包 input 子目录下的离线合成计分文件；自测不需要预置输入。每个输出目录必须在本包内，使用不同空目录。

~~~powershell
python -B -X utf8 test_stats_sensitivity.py
$src = @('--bank','input/bank.jsonl','--nodes','input/nodes.json','--labels','input/labels.json','--stats','input/score/stats.json')
python -B -X utf8 sensitivity_cli.py leave-one-out @src --seed 20270103 --out-dir output/loo
python -B -X utf8 sensitivity_cli.py tipping-point @src --steps 0,2,5,10,15,20 --blind-bounds input/bounds.json --out-dir output/tipping
python -B -X utf8 sensitivity_cli.py alt-tests @src --seed 20270103 --out-dir output/alt
python -B -X utf8 rollback.py --out-dir output/loo --dry-run
python -B -X utf8 rollback.py --out-dir output/loo
~~~

无双盲界时省略 --blind-bounds 及其参数。非空目录默认拒写；--force 要求同类清单、精确文件集合、所有哈希与重渲染表格一致。回滚只删除清单中哈希匹配的规范文件及清单本身，保留目录和其他文件。

## 口径与边界

- 复用 schema.read、winter_guard.preflight、winter_cli.join、stats_export.export_metrics 与 contrasts。按题保留整数十二分量；校对同目录 metrics.json（存在时）、汇总表、主外模均差、暴露及门槛。原 confirmatory 原样保留。输入不提供可验证封箱证明，故所有附录一律 confirmatory_allowed=false，包括 complete=true。缺计划节点或盲裁键不齐按主链路拒绝，不代填。
- H1、H2、H3 的门槛依次 10、15、10 pp。外模只报均差。留一比较四领域和 W001 起每20题一批；基准和剔除后均以同一种子整题有放回抽样10000次，百分位线性插值。异号为红；进出零、跨门槛或绝对变化至少5pp为黄；其余为绿。5pp 仅为探索提示。无暴露的 H2 不可检验。
- 压力测试允许任意 k 道母题成为未决或边界题，分母不变，不是实际缺失率估计。H1 可行下限 −200pp，H2 为 −100×E pp，H3 为 −100pp。每个假设独立按损失降序取前 k，非三者联合最坏。逐题搜索首次严格低于门槛、非正和严格负向；展示网格不决定阈值。四平台双盲界为合并样本的 U 全不命中至全命中，宽度为 U/n，不与封闭实验效应相加。
- 符号检验剔除零差，精确二项双尾。Wilcoxon 剔除零差，绝对值并列取平均秩，秩乘二后动态规划枚举符号分配子集和，较小尾概率加倍并截于1；全零按 p=1。以领域固定配额、整母题为簇重抽10000次。备选原始 p 与 Holm 判定的比较仅用于口径诊断，不替换原检验。LaTeX 是适用于已有中文环境的原生 tabular 片段，做结构和转义自检，未调用排版引擎。

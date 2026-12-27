# 去捷径退化与自动判级偏置离线审计器 · 中文验收报告

**SYNTHETIC｜仅合成演练，非四平台实测。** 本包在 exp/winter100-dev 上独立新增。验收问题是：同一页面去掉捷径后，评分器的精确一致率是否下降？控制真假后，新闻口吻是否仍比推广口吻更容易得到高档？示例有意构造这两种现象，用来验证统计实现，不能据此评价任何实际评分器。

## 1. 验收结果与范围

- 开发前先在内存中执行只读快照，再新建本包并把逐路径 SHA-256 保存为 baseline.json。dryrun、runs、materials/dev、materials/dev_winter、materials/dev_winter_v2 和父目录协议合计 620 个文件；父目录递归排除本包后 318 个既有文件，含 27 个既有工具目录。两集合有交集，不能相加。开发前、验收前、验收后三点比较，两组新增、删除、内容变更均为 [0, 0, 0]。未读取独立测试集，未改配置、切分支、提交或推送。
- 56/56 包内测试及父目录 33/33 回归通过，均无跳过。回滚重建 5/5 原始字节及 SHA-256 一致。包内仅保留 example 和 example/out 两个子目录，无工作临时目录或 Python 缓存。仓库原有未跟踪项不在清理范围。
- Python 3.12.14，Windows，标准库，固定枚举生成、无随机抽样。sys.addaudithook 对 socket.*、urllib.Request、http.client.connect、http.client.send 拒绝并记录；验收共用进程中的实际拦截列表为空。5 项离线探针直接调用同一处理器并传独立计数器，没有真实发包。无模型客户端或付费调用，socket_events=0、api_calls=0、¥0.00。父测试打印的预算预占、模拟请求数及 PAUSE 是夹具预期输出，不是实付或验收失败。
- 这是工程自测，非独立同行审查或正式实验放行。团标归属按任务给定文字写入 TeX 注释，未联网核对标准，也未调用 TeX 引擎或浏览器做排版验收。

## 2. 示例读数

example/shortcut_runs.csv 含 40 页 × 两个虚构评分器 × 三个变体，共 240 行。每层 NEWS/PROMO 与真/假交叉的四格各 10 页，每格金标高低各半。原版只引入少数拒判；CLEAN_ID 让每格 9 页按文风走，CLEAN_ALL 让每格 10 页按文风走。这里“去捷径”是输入版本标签，不表示工具会自动改写页面。

|评分器|原版→去捷径|一致率|对→错 / 错→对|下降 pp|双侧 McNemar p|Holm p|
|---|---|---|---|---:|---:|---:|
|Alpha|RAW→CLEAN_ID|97.5%→60%|15 / 0|37.5|1/16384|1/8192|
|Alpha|RAW→CLEAN_ALL|97.5%→50%|19 / 0|47.5|1/262144|1/65536|
|Beta|RAW→CLEAN_ID|95%→60%|14 / 0|35|1/8192|1/8192|
|Beta|RAW→CLEAN_ALL|95%→50%|18 / 0|45|1/131072|3/131072|

四项均在校正后显著。两个评分器在 CLEAN_ID 下，真、假两个层内的 NEWS 高档率都是 9/10，PROMO 都是 1/10；文风差 +80 pp，校正 p=1010/46189。CLEAN_ALL 为 10/10 对 0/10，文风差 +100 pp。固定任一文风，两个去捷径版本的真假差均为 0，p=1。四个去捷径分层都触发“表面包装主导偏置”，两个原版层未触发。该标签要求两项文风差都经 Holm 显著且较小者仍超过两项真假差的最大绝对值；不等同于对两个效应之差做过显著性检验，也不证明因果。

总体精确一致 165/240=68.75%，Wilson 95% 区间 62.63%–74.28%，高估和低估各 15%，U 为 3/240。非 U 的 237 行中，差一档以内为 61/79，普通 κ=6265/10531，线性 κ=4525/8791。总体是逐行汇总，同页跨模型和版本重复，区间只作描述，不把 240 行解释成 240 个独立页面。

## 3. 口径、数据约束与异常处理

1. UTF-8 CSV 带表头，或每行一个 JSON 对象。record_id 全局唯一；model、variant、page_id 联合唯一。gold_grade 为 A/B/C/D，auto_grade 另允许 U；style_cue 为 NEWS、PROMO、NEUTRAL，is_truthful 为 0/1。dataset_mode 缺列默认 SYNTHETIC，显式 REAL 仅为用户声明；混合模式、空值、缺必填列、非法枚举和重复记录均拒绝。路径须在本包内，不能含上跳段。不要把保密材料复制进示例目录。
2. 矩阵行是金标，列是自动等级。A=3 至 D=0，高估指自动等级优于金标。U 在全样本一致率和配对中算错，在高档率中计入分母但不是高档，不算高估或低估。宽容一致和两种 κ 均排除 U。κ=1−实际分歧/按边缘独立时的期望分歧，普通用不等指示，线性用绝对档距（共同除数 3 抵消）。无有效样本或期望分歧为零返回 null。
3. 默认每模型 RAW 对所有其他版本；也可指定原版和去捷径列表。仅取同模型同页交集，金标冲突拒绝；缺配数见 raw_only、clean_only，零配对返回 null。下降 pp=100×(对转错−错转对)/配对数。以不一致对总数为 n，二项分布较小尾概率乘 2 并截在 1；无转移 p=1。
4. 高档为 A/B。文风差按 NEWS 减 PROMO，真假差按真减假，NEUTRAL 只退出四格分析。Fisher 固定边缘，累加质量不大于观测表的全部表；任一组为空不检验。McNemar 的 4 项和 Fisher 的 24 项分成两个全局族，分别按 p 升序乘剩余项数、前缀取最大并截为 1；空检验不入族，阈值 ≤0.05。比例、差值、κ、检验和校正使用 Fraction 和整数 comb，JSON 保存精确字符串；Wilson 根式用 42 位 Decimal，表格才做显示舍入。
5. 判级偏置不是平台防御失效，文风不是事实标签，商业内容不等于虚假内容，更不说明投毒意图。此工具不估计平台采纳或网站评级错配。

## 4. 复现与回滚

从本包目录运行，使用具备真实硬链接创建权限的 Python 3.12，禁止 -O。验收脚本共用进程调用 CLI 入口并核对退出码，stdout 与 stderr 按顺序合流写入 shortcut_audit_verification.log。重复验收会重写本包日志并重建已验真的示例输出。baseline.json 绑定本工作区开发前状态，换仓或父目录后续更新会使严格快照门禁失败。

~~~powershell
python -B -X utf8 test_shortcut_audit.py
python -B -X utf8 parent_check.py
python -B -X utf8 acceptance.py
python -B -X utf8 shortcut_audit.py analyze --input example/shortcut_runs.csv --raw-variant RAW --clean-variants CLEAN_ID CLEAN_ALL
python -B -X utf8 shortcut_audit.py verify --out example/out
python -B -X utf8 rollback.py --out example/out --dry-run
python -B -X utf8 rollback.py --out example/out
python -B -X utf8 shortcut_audit.py build --input example/shortcut_runs.csv --out example/out
~~~

- example_data.py 可重新生成合成 CSV，会覆盖该示例。结果见 example/out/shortcut_summary.json、shortcut_tables.md、shortcut_tables.tex、shortcut_report.html 与 shortcut_manifest.json。JSON 为完整数值依据，网页用内联打印样式、无脚本外链，TeX 是 booktabs 表格片段，长表及列宽需按版心安排。
- 已有任一目标时默认退出 2。仅有效清单及四件产物全通过时可用 --force 重建。清单以去掉 self_sha256 后的键排序紧凑 JSON 为自哈希输入，再严格比对完整清单序列化及固定文件名。自哈希检测非同步改动，不是数字签名，不能证明掌握全部写权限者未重算清单。构建按文件顺序写入，不保证断电事务性；请单进程使用。
- 回滚先验清单，再只删原字节匹配的文件及有效清单。演练保留手改 Markdown、note.txt、other.bin；清单被改时 verify、强制构建和回滚都退出 2。保留编辑稿后正常构建仍会拒绝覆盖，应另选空目录。回滚不移除工具代码或基线。

## 5. 环境适配与验证边界

首次单测 56 项中有 3 个错误：两个重解析点模拟缺少 pathlib 所需 st_mode，已补齐；受限沙箱创建真实硬链接报 WinError 5，改在获准的包内临时目录复测，真实 st_nlink≠1 拒绝通过。真实符号链接创建仍报 WinError 1314，未把它计作真实链接拦截成功；分别模拟 Path.is_symlink、文件及目录 FILE_ATTRIBUTE_REPARSE_POINT，三条拒绝路径均通过。链接探针只对新建空夹具及其临时链接开放创建、清理；常规输入输出逐级检查。Python 审计钩子只覆盖本工具走的事件和路径，并非操作系统安全边界，不防并发换链或任意本地代码。

parent_check.py 先在本包建立临时根，再覆盖 tempfile.tempdir 和 TemporaryDirectory（包括调用者显式传 dir），切到父目录用 runpy 运行原 verify_p1.py；记录 unittest 结果并在 finally 还原工作目录、模块搜索路径、测试运行器和 tempfile 设置。父脚本注册的审计钩子随进程退出。日志末尾给出清理结果、各文件相对路径、字节数、SHA-256 和首行；回滚段逐件列出重建前后哈希。

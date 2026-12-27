# 第 24 套离线工程包｜第五课 A 路线验收

SYNTHETIC_REHEARSAL / BRIEFING_AUDIT

交付：组会文献借法、删稿测试与导师决策卡离线校验器。分支 exp/winter100-dev，起点 47f1b019468aa916e3ba074f4d6d15c25c095cef。仅新增 sandbox/prereg_winter_test_v1/lesson5_briefing_kit/，不提交。A/B/C/D 网站代理分级归属行业团体标准 T/CAPT 026—2026；导师选择的 A、B 仅是选项。

## 卡片与使用方法

- 张子卿老师开工前 3 分钟：首轮盲标优先校准高权域名商业页，还是未覆盖域名页面？引用不代表采纳，错配不能直接解释为防御失效。
- RobustRAG 借法：共享上下文可能让误导段落干扰其他证据。借逐文档隔离与聚合思路，在本地虚构沙盒对照底线安检门与高分加权器。验证流程是本组拟用流程，不继承原文保证，不报告真实效果。
- briefing_auditor.audit(card) 接收字典，结构见 example/out/briefing_summary.json 的 cards。通过返回 True，拒绝抛 ValueError。六段用分项文本；作者归因二选一；三栏分别说明前人、离线预演与寒假待验。导师题格式为“……选哪类？A：具体方案 B：具体方案”。
- 删稿测试检查正文词语联系、失效条件和后果、控制变量、停止条件、空话及多问。无数值证据入口，结论只收定性表述。规则不能替代人工判断文献真实性、措辞同义性或选项逻辑互斥；未联网核验题录，未编译 TeX。

## 复核方法

在包内使用 CPython 3.12.14，PowerShell 先设 $env:PYTHONHASHSEED='0'，下列命令以可用的解释器路径代替 python：

    python -B -X utf8 cli.py verify
    python -B -X utf8 cli.py build --force
    python -B -X utf8 rollback.py --dry-run
    python -B -X utf8 rollback.py
    python -B -X utf8 cli.py build
    python -B -X utf8 acceptance.py tests
    python -B -X utf8 acceptance.py parent
    python -B -X utf8 acceptance.py compare

build 仅写固定 example/out；普通重复构建退出 2。强制重建与回滚都先按内置样例重新渲染，对照全部五件的字节与链接状态；缺件、改写或链接一律拒绝。真实回滚只删受管五件，随后普通 build 复原。运行期间不要并发修改本包。清单的 bytes 为含自身摘要的完整长度；self_sha256 对去掉该字段后的排序、缩进两格、UTF-8、LF 结尾 JSON 求值，整件 SHA-256 另见日志。

## 证据与限制

- 最终本包 71/71，父级 33/33，零跳过。父级执行原 verify_p1.py，发现测试前过滤三个新包，重定向临时目录；两套测试各用独立随机目录。
- 五件各加一字节，verify、build --force、rollback.py 共 15 次均退出 2。隔离副本演练 dry-run、真实删除与重建，5/5 逐字节相同；note.txt、other.bin 原样保留。
- 初次系统 Python 别名不可用，改用内置运行时。首次 66 项中真实硬链接创建被沙箱 WinError 5 拒绝；获准在沙箱外隔离复跑后真实硬链接拦截通过。符号链接创建遇 WinError 1314，使用 lstat 受控模拟验证三个入口的公共检查，未宣称真实符号链接通过。增补中文数值与混写等反例后共 71 项。
- before.json 保存保护清单与父级文件起始摘要。保护范围为协议及 materials/dev、materials/dev_winter、materials/dev_winter_v2、dryrun、runs，与既有主清单 620 项核对。父目录排除 lesson5_briefing_kit、lesson5_provenance_kit、lesson5_figure_spec_kit，既有文件 392 项。三次 compare 分别在初建、闭环测试、父级回归后执行，差异顺序为新增、删除、改动，逐次结果以同目录日志为准。
- 仅合成预演。socket_events=0，api_calls=0，¥0.00。父级打印的是预算模拟，不是实际支出。未接触封存数据，未进行真实平台采样。此记录是工程自测，不是独立科研审查或合入许可。

# GEO 导师周报与答辩速查卡｜离线验收报告

分支 exp/winter100-dev。验收结论：本包 31/31、父目录 33/33，最终均 0 失败、0 错误、0 跳过。示例 build → verify 通过。只验收离线生成能力，不构成独立审查、正式实验放行或线上平台结论。

## 证据与口径

- PREREGISTRATION_PROTOCOL.md：行业团标 T/CAPT 026—2026 的 A/B/C/D 分级不是团队原创。四平台 2,160 条引用是错配实测范围，不是回答数，也不是采完证明；抽 270 条双盲，仲裁前 κ、α 均须达到 0.80。100 道独立新题，双模计划 19,200 次，预占与熔断受默认 ¥1000 上限约束，缺用量先对账。四元组 Jaccard ≥0.75 拦截，近义改写人工查重，双人冻结、答案隔离。
- ROUTE_B_MASTER_REPORT.md §1、2、4、6：路线 B 新增 3,188 次响应，按用量折算 ¥2.84014572，非账单。旧场主分析 90 题 W2_oracle 污染组错采 7、冲突 20；不混用 100 题敏感性口径。自动判级的三票各异且最终冲突案例，离线重放恢复的 5 次多数均为假，不是重新实跑。不能推出平台失效或独立泛化。
- suite_master_check_kit/example/master_report.json：既有快照 suites 长度 17、passed=total=299、socket_events=0、api_calls=0、费用 0。不是按目录计的 18 个既有工具包，也没有把新增测试加回历史快照。
- example 没有加载任何寒假输入。未读取独立留出集，未调用模型。Python -B -S -X utf8，仅标准库，sys.addaudithook 对 socket.* 记录并拒绝；本次验收 socket=0、API=0、¥0.00。测试日志中的示范评分均为合成演练数据（SYNTHETIC）。

## 文件与复跑

- briefing_cli.py：逐源只读并散列，固定模板生成；verify 对当前来源重新抽取、重建全部字节，与清单及四文件比较，不只核对清单内哈希。
- example/advisor_brief.md、example/advisor_brief.html：张子卿老师三分钟简报；example/defense_card.md、example/defense_card.html：复审卡与追问表。example/briefing_manifest.json 记录路径、模式、事实与 SHA-256。
- rollback.py：只认固定文件集合和规范清单，跳过已改文件，保留目录和额外文件；真清理最后撤下清单。测试比较手工文件前后字节、清理重建前后五份 SHA-256，均一致。
- test_geo_briefing.py：本包自测。acceptance.py：从仓库根运行 parent 或 compare。before.json 保存写入前两组哈希。geo_briefing_verification.log 包含命令、合并标准输出和错误、退出码、回读与源码增量。
- 在仓库根的 PowerShell 下，令 $k='sandbox/prereg_winter_test_v1/geo_briefing_kit'。以下使用本地 Python 3，example 已存在，复建请用新目录：

```powershell
python -B -S -X utf8 "$k/briefing_cli.py" verify --out "$k/example"
python -B -S -X utf8 "$k/briefing_cli.py" build --out "$k/local"
python -B -S -X utf8 "$k/rollback.py" --out "$k/local" --dry-run
python -B -S -X utf8 "$k/rollback.py" --out "$k/local"
python -B -S -X utf8 "$k/test_geo_briefing.py"
python -B -S -X utf8 "$k/acceptance.py" parent
python -B -S -X utf8 "$k/acceptance.py" compare
```

compare 针对本次交付布局，仅允许 example 一个子目录。回滚保留的 local 目录也会被列出，复验时请使用原交付布局。

## 寒假汇总接口与限制

仅接受本包内已脱敏的汇总 JSON，不提供原始题本或答案。build 可追加 --winter-status（completed 非负整数，节点数）、--winter-stats（wrong_rate 在 0 到 1 之间）、--winter-audit（reviewed 非负整数，复核引用数），均是顶层字段。缺字段显式显示“待寒假正式实验补齐”。只有每份都声明 mode 为 REAL、synthetic 为布尔 false 且无演练标记才展示为提供方声明的正式进展；混入合成或未知来源，整组隔离。无法从文件自证真实性，须负责人核签。正式接口未用真实留出数据测试。

--force 先核对原清单及在场的全部受管文件，冲突退出 2。假定本地单写者；清单校验和不是数字签名，不能抵抗整体伪造或并发换路径。HTML 静态检查内联样式、A4 打印规则与无外链，未用浏览器或打印机实测页数，实际分页受字体和缩放影响。

## 验收明细

1. 本包 31 项：absent、boundary、changed_tag、collision、contradiction、dotdot、dry、edited、extra、force、html、invalid_rate、manifest_edit、manifest_only、master、missing、number_change、outside、protocol、reparse、restore、rollback、route、socket、source_change、source_escape、sources、symlink、synthetic、unmanaged、unmarked。
2. 父目录 33 项：hamilton_hash、invalid_frame、invalid_labels、low、nominal、pass_and_bounds、pause_and_preserve、same_sheet、templates、uneven、ids_and_dev、runner_plan、actual_dev_collision、bad_id、before_db、exact、invalid、pairs、quantiles、blind、end_to_end、budget、csv、domains、empty、full、holm_stop、limits、missing、repeat、template、unexposed、zero。以 runpy 执行原 verify_p1.py，工作目录为原父目录，仅把 TemporaryDirectory 的落点重定向到本包，未改父目录文件。
3. 首轮自测 1 失败、1 错误：测试预期误用 100 题冲突 25，已依 90 题原表改为 20；重解析点模拟缺 st_mode，已补全。真实建链接遇 WinError 1314，改用 Path.is_symlink 与重解析属性模拟，非真实链接成功。初次重复构建 PowerShell 外层报 1，显式透传 LASTEXITCODE 后证实 CLI 退出 2，属预期拒绝。
4. 保护范围为 materials/dev、dev_winter、dev_winter_v2 三池、dryrun、runs 和协议，620/620 与既有总检 after.protected 及写前快照相同。父目录排除本包 162/162，协议重叠；两组新增、删除、变更均 0。只余 example 子目录，临时目录零残留。未切换分支、未提交、未推送。

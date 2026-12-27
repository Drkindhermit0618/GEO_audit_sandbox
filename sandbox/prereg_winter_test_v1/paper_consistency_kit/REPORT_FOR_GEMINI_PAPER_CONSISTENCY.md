# Winter100 论文一致性体检器验收报告

分支 exp/winter100-dev。仅新增 sandbox/prereg_winter_test_v1/paper_consistency_kit/ 下五个文件。Python 3.12.14 标准库，无安装、无提交或推送。仅用合成数据验功能，未读取独立测试集。结论是本地自测通过，不是论文结果认证或独立放行。

## 完整性

- 保护清单 620 → 620 | 新增 0 删除 0 变更 0 | SHA-256 ac3999b2bcf95dc0eda6eda4cd54091dba0cc87f2f1c1059f75744167510c353 → ac3999b2bcf95dc0eda6eda4cd54091dba0cc87f2f1c1059f75744167510c353
- 父目录既有文件 108 → 108 | 新增 0 删除 0 变更 0 | SHA-256 44d9104172774567d75d4dda6eac92eca62d23e1720ac6d307cd75ccdff57f94 → 44d9104172774567d75d4dda6eac92eca62d23e1720ac6d307cd75ccdff57f94

复用 suite_health_kit/run_full_suite_check.py 的 protected()、协议 PIN 与 tree()。保护集合为协议及 materials/dev、materials/dev_winter、materials/dev_winter_v2、dryrun、runs；另一集合为父目录所有文件排除本包。摘要以 json.dumps(相对路径到文件摘要, sort_keys=True) 的 UTF-8 字节计算。写前全量键值在日志 [5]，写后逐键比较，差异为空。

## 契约与判读

- PREREGISTRATION_PROTOCOL.md：100 母题、2,160 条引用、双盲复核 270 条、双模型计划 19,200 次，不是已采量或实付量。分级沿用 T/CAPT 026—2026。冬版 H/L 表示一致/错位，不与历史分层合并；英文译名是可改模板，不当成协议原文。引用不等于采纳。
- stats_export.py：使用 n、exposed、complete、confirmatory.H1–H3 和 metrics.summary；未完成时拦截确认性措辞。外模仅描述，不重算显著性。建议明确写 stats.confirmatory.H1.mean_pp=12.34、stats.confirmatory.H1.ci95.0=1.2 或 metrics.summary.answers.0/H/W2.rates.right=85.00%。百分号把比例乘 100，百分点直接比；无值或路径不存在报红。裸 n= 按母题解释，子样本宜用完整锚点。
- paper_tables_kit/export_paper_tables.py：真实调用 main，覆盖 T1–T5、多面板、同表头不同项目、复合行键、空值横线、区间及转义。以 tables.md 为准，缺失时用 tables.tex。diff-tables 要求完整面板集；check-draft 仅比对识别到的面板，传表却无匹配则阻断。默认绝对容差 0.005，按展示单位 Decimal 比较，表内整数精确比；p 值建议另设更小容差。
- RED 返回 1，YELLOW 和 PASS 返回 0，路径、配置或覆盖拒绝返回 2。文件与行号见 JSON findings 和中文 Markdown。图表编号与内部代号为警告。文本规则逐行检查，团标引注按整稿判定，支持跨文件标签与已引用 BibTeX 条目；非 TeX 编译器，不展开宏、不推断无标签数字，复杂跨行表、否定语境、译名需人工复核。

## 用法

在本包目录执行；示例输入为使用者自备文件，输出放在稿件目录外。check-draft 除 --draft 和 --out-dir 外均可省略；稿件可为文件或目录。

    python -B -X utf8 consistency_cli.py init-rules --out-dir rules
    python -B -X utf8 consistency_cli.py check-draft --draft manuscript --stats stats.json --metrics metrics.json --tables standard --bib refs.bib --rules rules/rules.json --out-dir review
    python -B -X utf8 consistency_cli.py diff-tables --draft pasted.tex --tables standard --tolerance 0.005 --out-dir compare
    python -B -X utf8 rollback.py --out-dir review --dry-run
    python -B -X utf8 rollback.py --out-dir review
    python -B -X utf8 test_paper_consistency.py

产物为 rules.json、check.json/check.md 或 diff.json/diff.md。任务分目录；默认拒绝已有目标。--force 仅接受固定文件集合、规范清单及内容摘要均通过的同类输出。禁止上级路径、链接和重解析点。回滚只删除未改产物并撤销清单，保留人工改稿与目录。清单是本地误改检测，不是第三方签名；不要并发改写目录。

## 实测

本包首轮 26/26，扩展后 32/32；父目录 verify_p1.py 33/33。均无失败、跳过。回归由 runpy 执行原入口，仅在进程内把临时目录重定向至本包。CLI、测试、回归均挂接审计钩子，socket 事件 0，API 0，费用 ¥0.00。回归输出中的节点、预占额为合成计划。无临时目录残留。

Windows 创建链接返回 WinError 1314，采用受控 Path.is_symlink 模拟，未宣称真实链接创建成功。独立副本 dry-run 全量摘要不变，实清后两份源码与原件字节一致；另一次保留人工 Markdown、删除未改 JSON。回滚前后摘要见日志 rollback before 行。

实测项：test_cell, test_check_tables, test_complete, test_counts, test_credit, test_custom, test_directory, test_exact, test_extra, test_force, test_incomplete, test_latex_tables, test_link, test_manifest, test_md, test_metrics, test_missing, test_original, test_parent, test_placeholders, test_rollback_copy, test_rounding, test_rules, test_sequence, test_socket, test_structure, test_terms, test_tex, test_tex_percent, test_tolerance, test_unowned, test_zero_tolerance。

## 交付清单

相对本包，以下均为全文件回读。报告 REPORT_FOR_GEMINI_PAPER_CONSISTENCY.md 的字节数与 SHA-256 在日志末尾；日志 paper_consistency_verification.log 的最终指纹在交付消息，避免自引用。

| 文件 | 字节 | SHA-256 | 首行 |
|---|---:|---|---|
| consistency_cli.py | 17847 | 3708aba435fa7420fe8f9629d23a83377329a575b007642ef9fbf897fff5d2ad | """Winter100 离线稿件体检。每项任务独占输出目录。""" |
| rollback.py | 1107 | d95e049301fc3ab6a6165f8771560605282a90e5df1b1d2d2a96e5a0be15778f | """只清理校验通过的自动产物，不删除目录。""" |
| test_paper_consistency.py | 9895 | 3199f5d1d6f178eb1bc46c33e39a7b03b09892379f20b0887fe134a20a80132c | """合成数据验收；直接运行，不创建字节码。""" |

验收记录结束。

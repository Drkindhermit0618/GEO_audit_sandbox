# 四平台 270 条盲审包验收：源数据未核实，禁止发放

分支 exp/winter100-dev，HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef。Codex / 本地 Python，未请求外部网络，模型 API 0 次，¥0.00。测试输出的预算是 mock 预估，不是实付。

## P0：没有找到可验证的实测抽样框

- data/pilot/inbox 仅 README.md。目录检索覆盖工作树中未跟踪文件，排除 .git、虚拟环境、缓存、node_modules 和 test 目录。核对 CSV/TSV/JSONL 行数与表头、表格及文本字段线索，未定位到四平台逐引用实测表。不据此推断仓库外的数据情况。
- sandbox/dryrun/platform_audit_kit/online_vs_offline_protocol.md 的 1,920 + 240 是计划回答份数，不是逐条引用。platform_audit_template.xlsx（SHA-256 ab91055bf78cb9b67f4ba887ed9ef739eaf99c80d81554f8d4ccb3874722b109）采集明细 2,163 行含表头，仅示例-S00、示例-S01 有 record_id；cited_urls_count、cited_grades_list、top1_source_grade 不能替代稳定引用号和逐条 URL。pilot/GEO预实验记录模板.xlsx 引用记录的引用编号非空数为 0。collector/local 的测试输出和开发集评分不是实测来源。
- 豆包、DeepSeek、腾讯元宝、千问各平台及各自 A/B/C/D/U 分层总量、配额均为未知，不按等量推算。实抽 0/270。未生成 blind_review_coder_a.csv、blind_review_coder_b.csv、blind_review_sealed_key.csv；正式 BOM、行数、唯一性、配额和泄露检查均未执行。不得将合成数据分发。
- 待补：本地实测文件路径、SHA-256、字段映射及问答和原页证据。需要 2,160 个唯一 citation_id、platform、original_grade、URL、域名、标题或发布方、question、answer、page_evidence。父版路径/哈希、候选修订/路径：—（无修订任务）。

## 复核与回灌契约

dual_blind.sample(rows) 按平台×原评级含 U 分层，各层取整除 8 后按余数降序、同分层名升序补至 270。层内按 SHA256(winter-v1:加稳定引用号) 升序不放回；匿名号为 SHA256(blind:加稳定引用号)，无另设随机种子。winter_guard.preflight(rows)、check_plan(records)、checked_score(records, rows, **options) 管理 W001–W100 和 19,200 节点，不用于引用抽样。

协议 §2 要求隐去平台。templates(rows, directory) 还遮盖网址和域名，不能直接作为保留网址的导出器。真实发放前需核对 URL、发布方与问答是否暴露平台或等级；钥匙表仅留管理员。sample_id 对应 blind_id，human_grade_ABCD 对应 content_grade（允许 U）。仅有这两列和 rule_clause、confidence_or_note 不足以调用 review_files(mapping, first, second, lock_path)：还需独立填写 citation_exists、visible_adoption（1/0/U）和非空 evidence_sentence，不可从原标签补填。各字段 κ 和 α 均须 ≥0.80，未定义或不达标保留首轮、暂停并全样本重盲标。

## 已执行的离线验收

- unittest 自动发现 24/24 通过。测试用临时目录重定向到本包内。合成夹具 2,160→270，原生 A/B 表 BOM、行数、匿名号、空白标注和遮盖检查通过。两份相同合成答案调用 review_files，三个字段各 n=270、一致率 1、κ=α=1；锁表及临时文件已清理。只验证原生接口，不代表真实信度或自定义表已验收。
- 测试前后逐文件 SHA-256 比较：本预注册目录（排除本包）、sandbox/benchmarks、sandbox/dryrun、sandbox/runs、pilot、data 共 4,725 文件一致。协议 SHA-256 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。未读封存测试集。既有文件无差异，无需恢复。
- 日志 blind270_verification.log 保存命令、合并输出及退出码。首次解释器路径检查失败（环境路径不存在，退出 1），改用已安装的本地运行时；截断的检查已重跑。

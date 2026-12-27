# AI 搜索信源分级的适用边界 | When does source grading help?

[论文标题 / Paper] · [版本与提交 / Tag and commit] · [DOI] · [代码与数据许可 / Licenses]

## 研究范围 | Scope

A/B/C/D 信源分级源自行业团体标准 T/CAPT 026—2026，不是团队原创。团队原创贡献为四平台引用错配实证测量、受控抗投毒压测、去捷径基准与适用边界发现。
A/B/C/D grades come from industry association standard T/CAPT 026—2026. Our contributions are empirical measurement of citation grading mismatches across four platforms, controlled poisoning-resistance tests, a shortcut-controlled benchmark and identification of applicability limits.

豆包、DeepSeek、腾讯元宝和千问只作既有引用审计。网站代理评级 A/B 高于页面判定记为错配，不代表投毒或防御失效。引用不等于采纳。未覆盖域名 U 分别按全部命中和全部未命中报告上下界。
We audit existing citations from Doubao, DeepSeek, Tencent Yuanbao and Qwen. An A/B site proxy above the page grade is a mismatch, not evidence of poisoning or defense failure. Citation is not adoption. Bound unknown domains (U) by counting all and none as matches.

## 离线复现 | Offline reproduction

从仓库根目录进入下列工作区。记录 [系统 / OS]、[Python 版本 / version]、[依赖锁文件 / dependency lock]、[公开输入清单及 SHA-256 / public input manifest and hashes]。使用预装依赖和脱敏样例，先核对清单。以下命令只做本地回归，不生成正式结果。
Start at the repository root. Verify public fixtures against the manifest and use preinstalled dependencies. This smoke test does not produce formal estimates.

~~~sh
cd sandbox/prereg_winter_test_v1
python -B -X utf8 verify_p1.py
python -B -X utf8 release_package_kit/test_release_package.py
~~~

### 复现路线 | Workflow

按 PREREGISTRATION_PROTOCOL.md 固定分析计划。各阶段是操作顺序，不是文件直接串接。/ Follow the preregistered plan. Steps describe workflow order, not interchangeable file formats.

|阶段 / Tool|操作与校验 / Action and check|
|---|---|
|1. winter_collab_kit|用 collab_tool.py 拆合匿名任务，核对题号。Split and merge anonymous assignments; reconcile IDs.|
|2. snapshot_archive_kit|用 snapshot_tool.py 索引本地证据，核对摘要和双签。Index local evidence; check digests and dual sign-off.|
|3. authoring_qa_kit|用 qa_check.py 检查重复和文体捷径，人工复核改写等义。Check duplication and style cues; review semantic equivalence.|
|4. platform_citations_kit|用 citations_to_frame.py 将脱敏引用转为抽样框，保留 U。Build a sampling frame from sanitized citations; retain U.|
|5. model_adapter_kit|仅用 test_model_adapter.py 验证模拟响应，不加载真实凭证。Exercise mock responses only; no live credentials.|
|6. winter_cli.py|先查 --help；引用抽样与沙盒题本分开，题本只做 run --dry-run。Inspect help; keep citation sampling separate from sandbox dry runs.|
|7. paper_tables_kit|用 export_paper_tables.py 导出样例表，核对分母及缺失。Render sample tables; verify denominators and missingness.|
|8. release_package_kit|对独立发布副本执行下方命令，人工复查。Audit a separate staging tree, then review manually.|

~~~sh
python -B release_package_kit/release_audit.py --target staging --out-md review.md --out-json review.json --strict-release
~~~

报告必须新建在待检目录外。退出码 0 无红牌、1 拦截、2 参数或输出错误。扫描期间冻结目录。手工检查压缩包、图片、许可与历史记录；不公开盲标对照、原始回答、个人信息或封存题本。
Use fresh reports outside the stationary staging tree. Exit 0 means no red flags, 1 blocks publication, 2 indicates input/output error. Manually check archives, images, licenses and history. Withhold blind mappings, raw responses, personal data and sealed items.

## 正式结果 | Formal results

按题比较平台及防御，按页面评价分类器。区分线上观察与本地受控比较，不把样例表作为实证结果。
Compare platforms and defenses by question and classifiers by page. Keep observational and controlled evidence separate; sample tables are not findings.

|指标 / Outcome|结果 / Estimate and uncertainty|
|---|---|
|四平台错配及 U 界 / Mismatch and U bounds|[待寒假正式实验后回填] / [TBD after winter formal run]|
|仲裁前一致性 / Pre-arbitration agreement|[待寒假正式实验后回填] / [TBD after winter formal run]|
|H1 适用边界 / Applicability|[待寒假正式实验后回填] / [TBD after winter formal run]|
|H2 投票上限 / Voting ceiling|[待寒假正式实验后回填] / [TBD after winter formal run]|
|H3 文体捷径 / Style shortcuts|[待寒假正式实验后回填] / [TBD after winter formal run]|
|成本、缺失与偏差 / Cost, missingness and deviations|[待寒假正式实验后回填] / [TBD after winter formal run]|

引用与维护 / Citation and maintenance: [BibTeX] · [公开问题跟踪页 / Public issue tracker]

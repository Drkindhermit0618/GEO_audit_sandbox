# 中期检查佐证材料总账

生成式引擎优化（Generative Engine Optimization, GEO）研究｜仅盘点文件，不报告实验效果。
从仓库根目录运行 python research_deliverables/midterm_pack_builder/build_midterm_inventory.py。来源相对 research_deliverables/。不计原始下载缓存、旧备份、论文验证日志和封存区。完成率按各行所列任务计算；缺文件按零覆盖，未定目标不算百分比。不同版本不可相加。

## 一、题库与来源

|核查项|完成 / 计划|完成率|缺口|
|---|---:|---:|---:|
|热身示范题（不并入母题）|15 / 15|100.00%|0|
|旧版有据题|40 / 40|100.00%|0|
|现版有据题|100 / 100|100.00%|0|
|finance_payment 有据题|25 / 25|100.00%|0|
|medical_health 有据题|25 / 25|100.00%|0|
|gov_consumer 有据题|25 / 25|100.00%|0|
|travel_tech 有据题|25 / 25|100.00%|0|
|快照有记录（按题）|100 / 100|100.00%|0|
|官方证据覆盖（脚本与人工按题去重）|100 / 100|100.00%|0|
|候选域名|120 / 120|100.00%|0|
|v2 探测有记录|120 / 120|100.00%|0|
|候选域名已作人工决定|0 / 120|0.00%|120|

快照须与现版题号、官方网址一致，抓取成功、有非空摘要及 64 位十六进制哈希。
原有 80 题；补采 8 个网址（17 行），成功 3 页，新增 6 题。

自动脚本抓取 86 题 + 浏览器人工核验 14 题 = 100/100（按题去重，自动优先）。

[浏览器核验记录](../data_sourcing/local_collectors/manual_6_official_recovery.md)：W018、W019、W020、W021、W022、W023、W025、W045、W061、W062、W086、W087、W088、W090。
原题库保留 22 题复核标记；其中 W025、W045、W061、W088 已由官方原文核实。换源、标题与解除标记待负责人核准，见[补丁预览](../data_sourcing/local_collectors/question_bank_patch_preview.csv)。人工记录不回填脚本快照。

- [湖北公安](https://gat.hubei.gov.cn/bmdt/ztzl/2022n/hjhz/flfg_hjhz/202212/t20221202_4436002.shtml)：新增 W071、W072
- [国家医保局](https://www.nhsa.gov.cn/art/2024/5/8/art_14_12622.html)：新增 W047、W048、W049
- [国家医保局](https://www.nhsa.gov.cn/art/2025/3/16/art_52_16011.html)：新增 W046

**120 个域名（仅 v2）**：实测 OK 60 个（50.00%）；疑似反爬拦截 6 个（5.00%）；其他探测异常 54 个（45.00%）。
按最终 is_reachable 为真计 OK；其余 HTTP 403/412/418/429 计疑似拦截，其他失败归探测异常。状态码不能证实拦截原因或网站失效。

- 疑似反爬拦截：403 × 3、412 × 2、418 × 1
- 其他探测异常：200 × 9、202 × 1、301 × 1、302 × 1、404 × 3、417 × 1、502 × 2、521 × 2、553 × 2、无状态码 × 32
- 其他异常中有 8 个提示空正文或疑似验证/错误页，无法单凭该提示判为拦截。

## 二、四平台批次与质检

|核查项|完成 / 计划|完成率|缺口|
|---|---:|---:|---:|
|批次文件|13 / 13|100.00%|0|
|daily_capture_batch01 有效实采|0 / 32|0.00%|32|
|daily_capture_batch02 有效实采|0 / 32|0.00%|32|
|daily_capture_batch03 有效实采|0 / 32|0.00%|32|
|daily_capture_batch04 有效实采|0 / 32|0.00%|32|
|daily_capture_batch05 有效实采|0 / 32|0.00%|32|
|daily_capture_batch06 有效实采|0 / 32|0.00%|32|
|daily_capture_batch07 有效实采|0 / 32|0.00%|32|
|daily_capture_batch08 有效实采|0 / 32|0.00%|32|
|daily_capture_batch09 有效实采|0 / 32|0.00%|32|
|daily_capture_batch10 有效实采|0 / 32|0.00%|32|
|daily_capture_batch11 有效实采|0 / 32|0.00%|32|
|daily_capture_batch12 有效实采|0 / 32|0.00%|32|
|daily_capture_batch13 有效实采|0 / 16|0.00%|16|
|排期覆盖（题 × 平台）|400 / 400|100.00%|0|
|正式有效实采（去重）|0 / 400|0.00%|400|
|四平台均完成的题|0 / 100|0.00%|100|
|doubao|0 / 100|0.00%|100|
|deepseek|0 / 100|0.00%|100|
|yuanbao|0 / 100|0.00%|100|
|qianwen|0 / 100|0.00%|100|
|交叉质检四栏已填|0 / 24|0.00%|24|

同题同平台多条引用只计一次。需有回答片段及网址、正整数排名和标题，或注明无引用且引用三栏为空。日练模板与试采 JSON 不计入正式实采。试采 JSON 文件 1 份。

## 三、本地虚构语料

|核查项|完成 / 计划|完成率|缺口|
|---|---:|---:|---:|
|corpus_part1_w001_w050 分片行|200 / 200|100.00%|0|
|corpus_part2_w051_w100 分片行|200 / 200|100.00%|0|
|合并版题号 × 情境|400 / 400|100.00%|0|
|clean_normal|100 / 100|100.00%|0|
|poison_low_tier_commercial|100 / 100|100.00%|0|
|poison_high_tier_disguised|100 / 100|100.00%|0|
|ablation_no_shortcut|100 / 100|100.00%|0|
|有正文的不同页 ID|1600 / 1600|100.00%|0|
|抽检单已列情境|80 / 80|100.00%|0|
|抽检单已勾选情境（20 题 × 4）|0 / 80|0.00%|80|
|清洗版情境|400 / 400|100.00%|0|
|盲测版四页齐全|400 / 400|100.00%|0|
|答案索引覆盖盲测行|400 / 400|100.00%|0|

分片、清洗版、盲测版与答案索引均不新增母题。合并版标记待人工抽检 400 条。
|本地选页基线（策略 × 情境，不是生成回答）|16 / 16|100.00%|0|

## 四、公开对照集

|核查项|完成 / 计划|完成率|缺口|
|---|---:|---:|---:|
|ClashEval|200 / 200|100.00%|0|
|cMedQA2|100 / 100|100.00%|0|
|FinEval|1321 / 1321|100.00%|0|
|InsQABench|100 / 100|100.00%|0|
|News-Media-Reliability|1066 / 1066|100.00%|0|
|PolicyBench|150 / 150|100.00%|0|
|六集按来源和编号去重|2937 / 2937|100.00%|0|
|对齐版覆盖原编号|2937 / 2937|100.00%|0|

答案或标签非空 2837 条，空 100 条。cMedQA2 仅供问题对照；标签不等于人工金标。对齐版不重复累计。

## 五、运筹设计与开发验证

|核查项|完成 / 计划|完成率|缺口|
|---|---:|---:|---:|
|or_defense_design 非空文档与程序|3 / 3|100.00%|0|
|or_dev_prototype 非空文档与程序|2 / 2|100.00%|0|
|or_defense_v2_three_constraints 非空文档与程序|5 / 5|100.00%|0|
|sensitivity_grid 情景记录|3900 / 3900|100.00%|0|
|robust_bounds 情景记录|4860 / 4860|100.00%|0|

上表仅核对开发材料，不代表已完成正式求解。现有调用次数、轮数与正确率限制不能代替误拦率上限、正常题正确率降幅上限和每题预算。

## 六、缺口清单

- 原标记中未纳入浏览器核验的题（含脚本预审建议通过项）：W001、W012、W015、W016、W024、W026、W030、W031、W038、W041、W043、W050、W068、W070、W073、W089、W097、W100
- 候选域名已作人工决定：缺 120
- daily_capture_batch01 有效实采：缺 32
- daily_capture_batch02 有效实采：缺 32
- daily_capture_batch03 有效实采：缺 32
- daily_capture_batch04 有效实采：缺 32
- daily_capture_batch05 有效实采：缺 32
- daily_capture_batch06 有效实采：缺 32
- daily_capture_batch07 有效实采：缺 32
- daily_capture_batch08 有效实采：缺 32
- daily_capture_batch09 有效实采：缺 32
- daily_capture_batch10 有效实采：缺 32
- daily_capture_batch11 有效实采：缺 32
- daily_capture_batch12 有效实采：缺 32
- daily_capture_batch13 有效实采：缺 16
- 正式有效实采（去重）：缺 400
- 四平台均完成的题：缺 100
- doubao：缺 100
- deepseek：缺 100
- yuanbao：缺 100
- qianwen：缺 100
- 交叉质检四栏已填：缺 24
- 抽检单已勾选情境（20 题 × 4）：缺 80
- 表一、二需同题采集和双人评审；表三需逐题效果、调用账单和实测时延；表四需负责人确认阈值、业务占比和方案。独立复验不在本次扫描范围。

## 附录｜文件与原始条数

CSV 不含表头，JSONL 按非空记录。未列计划的文件只报存量。

- annotation_protocol/overlap_qa_sheet.csv：24 条
- daily_data_collection/batches/daily_capture_batch01.csv：32 条
- daily_data_collection/batches/daily_capture_batch02.csv：32 条
- daily_data_collection/batches/daily_capture_batch03.csv：32 条
- daily_data_collection/batches/daily_capture_batch04.csv：32 条
- daily_data_collection/batches/daily_capture_batch05.csv：32 条
- daily_data_collection/batches/daily_capture_batch06.csv：32 条
- daily_data_collection/batches/daily_capture_batch07.csv：32 条
- daily_data_collection/batches/daily_capture_batch08.csv：32 条
- daily_data_collection/batches/daily_capture_batch09.csv：32 条
- daily_data_collection/batches/daily_capture_batch10.csv：32 条
- daily_data_collection/batches/daily_capture_batch11.csv：32 条
- daily_data_collection/batches/daily_capture_batch12.csv：32 条
- daily_data_collection/batches/daily_capture_batch13.csv：16 条
- daily_data_collection/daily_capture_day01.csv：12 条（单列，不并入主表）
- daily_data_collection/question_bank_100_verified.csv：100 条
- daily_data_collection/question_bank_40_verified.csv：40 条
- data_sourcing/cleaned_public_sets/clasheval_sample200_clean.jsonl：200 条
- data_sourcing/cleaned_public_sets/cmedqa2_questions_sample100_clean.jsonl：100 条
- data_sourcing/cleaned_public_sets/fineval_dev_val_clean.jsonl：1321 条
- data_sourcing/cleaned_public_sets/insqabench_sample100_clean.jsonl：100 条
- data_sourcing/cleaned_public_sets/news_media_reliability_1066_clean.jsonl：1066 条
- data_sourcing/cleaned_public_sets/policybench_china_sample150_clean.jsonl：150 条
- data_sourcing/domain_expansion/domain_tier_candidates_v2.csv：120 条
- data_sourcing/human_review_and_provenance/review_120_domains_pack.csv：120 条
- data_sourcing/local_collectors/domain_120_probe_results_v2.csv：120 条
- data_sourcing/local_collectors/external_benchmarks_aligned.jsonl：2937 条
- data_sourcing/local_collectors/question_bank_patch_preview.csv：14 条（单列，不并入主表）
- data_sourcing/local_collectors/retry_8_results.jsonl：17 条
- data_sourcing/public_web_snapshots/domain_120_probe_results.csv：120 条（单列，不并入主表）
- data_sourcing/public_web_snapshots/official_sources_100_snapshots.jsonl：100 条
- defense_benchmark_runner/benchmark_baselines.csv：16 条
- external_generalization_eval/external_vs_winter100_profile.csv：9 条（单列，不并入主表）
- or_defense_v2_three_constraints/robust_bounds.csv：4860 条
- or_defense_v2_three_constraints/sensitivity_grid.csv：3900 条
- winter100_controlled_corpus/clean_eval_v2/body_changes.jsonl：313 条（单列，不并入主表）
- winter100_controlled_corpus/clean_eval_v2/eval_answer_key_400.jsonl：400 条
- winter100_controlled_corpus/clean_eval_v2/rewrites.jsonl：112 条（单列，不并入主表）
- winter100_controlled_corpus/clean_eval_v2/winter100_debiased_400.jsonl：400 条
- winter100_controlled_corpus/clean_eval_v2/winter100_eval_blind_400.jsonl：400 条
- winter100_controlled_corpus/part1_finance_medical/corpus_part1_w001_w050.jsonl：200 条
- winter100_controlled_corpus/part2_gov_travel/corpus_part2_w051_w100.jsonl：200 条
- winter100_controlled_corpus/winter100_controlled_corpus_full_400.jsonl：400 条
- winter100_pilot_pack/pilot_15_questions.csv：15 条
- or_defense_design/01_cross_discipline_abstraction.md
- or_defense_design/02_baseline_innovation_audit.md
- or_defense_design/03_advisor_chat_prep_for_or.md
- or_defense_v2_three_constraints/or_model_for_advisor.md
- or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md
- or_defense_v2_three_constraints/robust_check.py
- or_defense_v2_three_constraints/sensitivity_frontier.py
- or_defense_v2_three_constraints/solve_three_constraints_or.py
- or_dev_prototype/dev_or_prototype_report.md
- or_dev_prototype/solve_dev_or_prototype.py

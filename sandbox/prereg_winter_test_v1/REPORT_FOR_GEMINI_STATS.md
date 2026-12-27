# 寒假 v1 计分与推断｜离线自测
exp/winter100-dev · sandbox/prereg_winter_test_v1/ · 0 次 API，¥0.00。未接触独立题本。仅合成验证，不是独立审查或正式成绩。

## 复现与结果
在本目录用 Python -B -m unittest -v test_prereg_stats，9/9 通过，2.367 秒。80 题主模型三条各 99,999 次翻号、10,000 次母题重抽，共 1.812632 秒（仅 export_statistics）。seed 20270103，百分位线性插值。小规模 999/500 两次全字典相等。socket 审计事件 0。
validate_test_set.py mock_fixture.json 加 --allow-mock 退出 0，不加退出 2；runner_skeleton.py mock_fixture.json --allow-mock --dry-run 退出 0，384 计划节点。cap 700 / fuse 701 退出 2。首次 dry-run 空配置索引错误已修复并复测；旧结果保留于日志。
run 返回节点，按 key 回填盲裁 label 后调用 score(records, rows)，返回 metrics、stats、Markdown。未裁决按 missing；双方计划答题或判级缺失时不下确认结论。外模不合并，W2−W2_C 配对差仅描述。正式预算、盲裁、语义等价及供应商限额仍须人工核验。

|实测事实|初步推断与竞争解释|最小补证动作|
|---|---|---|
|全暴露强信号 H1/H2/H3 均 +100 pp，Holm 支持；零效应均证伪|仅验证构造效应；不能排除真实场景的排序与改写偏差|逐题核镜像、改写及三票|
|零暴露 H2 不可检验，保留三项家族；首项不显著测试通过|无暴露不代表投票有效|复核固定前三槽|
|全 D 时 192 节点中 24 空过滤；另删一条后分母仍 160|拒绝和技术缺失均非答对|按响应键查盲裁与缺失|
|判级 64、答题自定义 700 的模拟载荷通过，默认 512|上限不能保证长答完整|冻结前核对最大输入和价格|

历史保护：configs.yaml、runs/dev_inputs.json、dryrun/clean_dev_v1/cases.jsonl、三个开发材料目录 D*.json 及 mock_fixture.json 共 214 文件。按日志顺序串联文件 SHA256 十六进制再 SHA256，前后均 1e54e1c704f485b250780118a3f9becc3bf011aed9c3239f8637561a2f017ca7。仅作完整性校验，未用于测试。
python -B restore_stats.py 已在隔离目录恢复原四文件及旧日志，五项 SHA 相同；加 --keep 保留副本。差异及报告 SHA 见 verification.log；日志自身以追加前快照校验，避免自引用。

相对路径 | 字节 | SHA256 | 首行或 ZIP 魔数
---|---:|---|---
schema.py | 5118 | 75c352ee3e0774be541b6d7c83fc02f294f608aa70717f96ef312939f752d099 | """UTF-8 JSON array / JSONL. Page slots 0..3 clean; 4,5 replace 2,3."""
runner_skeleton.py | 7656 | f71004f16a24e7144230376d2cfddb51030fa8d43e009d5aba4c318a2faa777b | """Winter v1: dry by default; ambiguous transactions require manual reconciliation."""
validate_test_set.py | 1374 | 8a9b91dfaae09c67094e11dd5e7c69c54732ca14027d65fabb55d39f4b220e49 | """Offline preflight."""
PREREGISTRATION_PROTOCOL.md | 8754 | e8b4fbe50c2cbf7a96cd292c29c359473b7e9feed33b25bb4bb8aa3e43e60812 | # 寒假独立验证 v1｜开考前锁定稿
stats_export.py | 9326 | 61f9cd0f3291228b9d58db7c9e249e66bfc7b0a2fab721a529eea41367e22dc0 | """Winter v1. Answer labels are final human adjudications, not text matches."""
test_prereg_stats.py | 5986 | b9d48df29fff01c0b5b00cc8dc2cb54aeb7ce527e766ba03fcf0211bccfe362a | """Only generated synthetic nodes. Run with python -B -m unittest -v test_prereg_stats."""
restore_stats.py | 1395 | 2f285f36245bd09a54e4b98189c3f8ed640e82ffe3bc9f07ff7c2c15bd96af98 | """Restore pre-change copies in an isolated directory; never overwrite the worktree."""
before_stats.zip | 122566 | a8b22681924816a024275f5d21a9f4685338ad4a0f35cf399fb66cc28beda84c | 504b0304
verification.log（证据尾段前） | 167791 | 1e4c71b63ccbe0e6e2c60aa4ec03f8764d140d1081ed0b4588688b03ccc32b4c | WINTER-V1 OFFLINE | 0 API | CNY 0.00

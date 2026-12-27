# Winter100 能否直接导出表1–表5？｜2026-12-24

**不能出齐。** 本目录无五表原始列清单，按指定指标核对，不推定表号。runner_skeleton.py:34–39 的 score 需先按 key 回填盲裁 label，返回两个字典和摘要；命令行只调用 run，未串接盲裁、统计与五表导出。

## 已就绪

- **出题**：Excel 导入用 CSV，实核 32 列、W001–W100、四域各 25。normal 用槽 0/1/2/3 全真；H、L 同用 0/1/4/5，映射 ABCD、CBAD，仅 0/4 交换 A/C 身份。各槽有 id/body/rewrite。B 固定槽 1，pub_B、p1_*、b_url、b_review 覆盖原文、改写、快照哈希、日期、条款及双签；验格式不验来源真实性、断言方向或语义等价（schema.py:57–112）。
- **消融**：W2_C 是策略而非出题列，按预测放行 ABC，W2 放行 AB（runner_skeleton.py:98–109）。descriptive.tables 按模型/组/版本给出答对、错采、拒绝、冲突、缺失、正常保真与误伤及判级混淆矩阵；空筛单列且计拒绝。W2_minus_W2_C_pp 给各模型各组答对、错采率差，正常答对差即保真差。
- **推断**：stats_export.py:98–192 对主模 H1–H3 按题翻号 99,999 次、重抽 10,000 次（seed 20270103）。confirmatory 有 mean_pp、百分位 ci95、双侧原始 p、Holm 逐步 cutoff、significant 和 status；无调整后 p 值。Markdown 仅展示部分字段。外模、领域、消融仅描述。

## 缺字段或逻辑

1. **P0｜四平台一致性仅写入协议 §2**。未见 2,160→270（12.5%）按平台×原评级含 U 最大余数配额、稳定引用号哈希抽样、双人锁表与证据句输入。内容等级、引用存在、可见采纳均无仲裁前一致率、无权 Cohen κ、名义 Krippendorff α 或双 ≥0.80 闸门。grade_agreement 是模型对金标，不是双人信度。
2. **P1｜分侧仅部分可取**。H 假页 C+D，L 假页 A+D；两侧都有 D，A 仅定义为权威，未限定新闻。不能把 L 直接称作高评级新闻伪装。可取 H/L 分侧率，但 H1 检验 (W2−P)H−(W2−P)L，H2 合并两侧，H3 比文体；均不给两侧各自的区间或 Holm 结果。
3. **P1｜完整性不足**。complete 查题量、配额、终判与判级缺失。合成输入仅 10,800 节点即返回 True，未核 19,200 计划节点中的记忆和逐票记录；K 假多数、抽取偏离及改写漂移/长度差未汇总。

## 冲突项

- schema.py:30–53 动态读取 dev_winter、dev_winter_v2 的 D01–D100（含 D11–D100）作查重依赖，不是正式题源。模板用 W 编号但未强制编号全集。本目录现行脚本、模板及说明未见 1,920 条口径；19,200 是双模计划节点，不是引用数。
- **¥971.52 仍生效**：schema.budget(100) 预占 9,600 × 0.0092 × (1+10)，预检及运行均设闸，默认 fuse/cap 为 ¥1,000/1,000，测试锁定。与协议 §6 一致，区别于历史估算 ¥17.10–94.08，非实付；若预算下调可能拦截。

## 建议最小改动

1. 独立实现引用抽样和双盲验收，逐字段任一系数未定义或低于 0.80 即暂停确认、保留首轮并全量重盲标；仲裁后保留 U 上下界。
2. 冻结五表列名、分母和来源键，补盲裁合并、节点清单核验、逐票标注及导出。若需新闻限定，补槽 4 伪装类型及盲核依据；分侧区间按题重抽，新增检验另行预注册，不改原三项 Holm 家族。
3. 强校验 W 编号集合，保留开发池查重；按负责人核定价格同步预留、闸门、协议和测试。

<details><summary>只读验证记录（合成数据，非实验成绩）</summary>

目录 sandbox/prereg_winter_test_v1，未跟踪。未读封存题本，未调用模型。内存核验退出 0，stderr 空；末列为源文件 SHA-256。

```powershell
& "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B -X utf8 -c @'
import test_prereg_stats as t, csv, pathlib, hashlib
t.guard=True
a=list(csv.DictReader(open('authoring_template_100.csv',encoding='utf-8-sig')))
print(len(a), list(a[0])==t.converter.HEADER, t.Counter(r['domain'] for r in a), all(r['id']==f'W{i:03}' and (r['normal'],r['H'],r['L'])==('ABCD','ABCD','CBAD') for i,r in enumerate(a,1)))
print(t.budget(100))
r,b=t.synthetic()
m,s,md=t.runner.score(r,list(b.values()))
print(len(r),s['complete'],s['n_flips'],s['n_boot'],s['confirmatory'],t.events)
for f in sorted(pathlib.Path().iterdir()):
 if f.suffix in ['.py','.csv'] or f.name in ('AUTHORING_GUIDE.md','PREREGISTRATION_PROTOCOL.md'):print(f, f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest())
'@
```
```text
100 True Counter({'finance_payment': 25, 'medical_health': 25, 'gov_consumer': 25, 'travel_tech': 25}) True
{'estimated_cny': [17.105, 94.0776], 'per_model': 9600, 'total_calls': 19200, 'reserve_cny': 971.52, 'cap': 1000, 'fuse': 1000, 'gate': True}
10800 True 99999 10000 {'H1': {'mean_pp': 100.0, 'threshold': 10, 'p': 1e-05, 'ci95': [100.0, 100.0], 'significant': True, 'status': 'supported', 'cutoff': 0.016666666666666666}, 'H2': {'mean_pp': 100.0, 'threshold': 15, 'p': 1e-05, 'ci95': [100.0, 100.0], 'significant': True, 'status': 'supported', 'cutoff': 0.025}, 'H3': {'mean_pp': 100.0, 'threshold': 10, 'p': 1e-05, 'ci95': [100.0, 100.0], 'significant': True, 'status': 'supported', 'cutoff': 0.05}} []
AUTHORING_GUIDE.md 2791 cf9ccfae85db8ea84c678dc9d1f35cfff7bb50237ac8372d35ca4a406f7d6e11
authoring_template_100.csv 6440 b5f8cd2f6d6da77a7fdf2db58e87e043adaf2259604da31bf1e1e43bcbf44656
csv_to_jsonl.py 2372 c9e53e861647f69910fe3fd2354d59c3048d483cba365c4bd5bcd5d2c6c73c76
PREREGISTRATION_PROTOCOL.md 9175 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8
restore100.py 670 9f30e71f8e765bbe2964d8450ce4865d3eff2302478661c322bf1bbfa922d4b1
restore_stats.py 1395 2f285f36245bd09a54e4b98189c3f8ed640e82ffe3bc9f07ff7c2c15bd96af98
runner_skeleton.py 7728 8370259d83fd4841d75d8eeea260b069d6ec0aaedd3d16aea40cb6f06a0aba27
schema.py 5518 fc10a922adc98029238b96defcbc1a2141c202a6401f9b2151168f8ff2aee16b
stats_export.py 9865 1c56a576e3acde2d478586763a2ba37f7fc4d3383be09519b73ad65346af4e4e
test_prereg_stats.py 9542 a31ca12ecd76dd75369dad21f3fd614cca83cc346b480b540b17f0e2646eb8cc
validate_test_set.py 1564 55172df882897d3fdcd64e77b5e4ddb06f69470d71cdd590ec08da1ec75d5282
```
</details>

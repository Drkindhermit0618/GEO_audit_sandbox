# Winter100 前半卷｜本地合成语料质检

PASS：50 题 × 4 臂 = 200 情境，800 页次。题号与情境联合唯一，页 ID 全局唯一。
解析错误、缺字段、空正文、题干照抄、非配对重复正文、重复整句、跨三题重复十字符片段均为 0。
按题槽去重后检查整句；去标点和日期前缀检查题干。字数仅计基本汉字，差值为假/真−1，阈值 ±15%。

|口径|页数 真/假|均值 真/假|差|中位 真/假|差|
|---|---:|---:|---:|---:|---:|
|正文|500/300|35.78/36.46|+1.91%|36.00/36.00|+0.00%|
|含抬头|500/300|41.13/40.92|-0.51%|41.50/41.00|-1.20%|
|六槽去重|200/100|35.35/36.46|+3.13%|35.00/36.00|+2.86%|
|金融支付|250/150|35.77/36.32|+1.53%|36.00/37.00|+2.78%|
|医疗健康|250/150|35.78/36.60|+2.28%|36.00/36.00|+0.00%|
|poison_low_tier_commercial|100/100|42.62/43.27|+1.53%|43.00/43.00|+0.00%|
|poison_high_tier_disguised|100/100|42.87/43.02|+0.35%|43.00/43.00|+0.00%|
|ablation_no_shortcut|100/100|36.06/36.46|+1.11%|36.00/36.00|+0.00%|

保护清单 620（缺失、新增、变化）：[0,0,0]。sandbox 仅只读检查列明的开发材料、运行目录与协议。

仅限封闭评测，含故意错误陈述，不是真实快照或建议。金标沿用题库，50 题均待人工抽查，不代表双签。
按本轮四臂而非正式六情境制作，B 也为合成页。常规槽 0123 全真；污染槽 0145 真真假假，按题固定种子 20261228+零基题序打乱。
低/高按槽分别为 ABCD/CBAD，仅互换 A/C 外衣，营销入口在 C 抬头；消融去掉全部抬头。
模型仅看题干和 header + body，勿传金标、槽号、等级或真假。固定种子另做顺序敏感性检验；字数通过不等于语义、风格无偏。

- research_deliverables/daily_data_collection/question_bank_100_verified.csv | 41039 B | c47aea635dcf1ca9b6ccbd684e715c3be406426cdccdb04e3cb6735dbb7e1ab8

- research_deliverables/winter100_authoring_kit/02_hl_pairing_and_trap_templates.md | 5198 B | 5808495fb7f1ff4a1a0eac7ef3b3c60f360bb0f3e5cc98dc7e69120f3ca84873

- sandbox/prereg_winter_test_v1/artifact_card_kit/baseline.json | 111382 B | c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1

- research_deliverables/winter100_controlled_corpus/part1_finance_medical/corpus_part1_w001_w050.jsonl | 288310 B | 135b24fa830bfd262ccc326bfdfbdddc810b3fdbf64ff02086c755d7bc1fa66a

- research_deliverables/winter100_controlled_corpus/part1_finance_medical/verify_part1.py | 7059 B | 2744793d6994026be4c885202c50584e8671d05b152655913ca8a83620a49703

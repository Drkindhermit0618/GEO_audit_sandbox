# 寒假采集质控与两阶段盲标

在仓库根目录运行，沿用 requirements.txt。所有输入及输出只放在已忽略的
`collector/local/`。每次使用新输出目录，避免覆盖原始文件。以下名称是示例。

## 1. 预注册和采集检查

冻结 UTF-8 的 bank.csv（或同字段 JSONL），例如：

```csv
question_id,scene
F-K01,金融理财
F-K02,消费维权
F-R01,合规咨询
```

覆盖条件是三层均非空且每格完成题库全量，不自行假设各层等额或固定 240 题。
answers.jsonl 用 collector.batch 的**原始输入**（也支持带“采集”表的 xlsx），
快照用同一批次的快照.jsonl。不要把输出记录.xlsx 当输入。多批合并时逐行合并对应
JSONL，确保每题每平台每轮一个主回答，交叉核对、App 加测另存。重复、题库外、
快照与回答不配对会阻断；零引用回答仍计一次。以下步骤均离线，ρ 示例不是实测结论。

```sh
python -m analysis.capture_qc --bank collector/local/bank.csv --answers collector/local/answers.jsonl --snapshots collector/local/快照.jsonl --rho 0.15 --d 0.05 --p 0.5 --out collector/local/qc
python -m analysis.blind export --batch collector/local/qc --format csv --out collector/local/forms
```

查看 qc.md 与 qc.json，每格未采题号见 cells.*.missing。private.json 是负责人保管的
映射，包含摘要、注册域名及评级，不交标注员。按回答内规范落地 URL 去重，优先可读快照；
跨回答保留重复出现的引用。非成功响应或抓取异常计失败，不等于永久失效。
无摘要或终判无法判断也计损耗。账号待补与 U 分列，U_domains 按出现过 U 的注册域名计。
有效引用包括可读的低评级与待定来源；精度规划只取 A/B 有效引用。

## 2. 先独立盲标，再冻结，最后仲裁

只分发各自的 left.csv、right.csv（也可用 --format jsonl）。
同一规范页同一快照只标一次。仅修改 grade，取 A/B/C/D/无法判断；不要改摘要、编号或表头。
导出白名单仅含 page_id、excerpt、grade，过滤常见链接。发布前人工核对正文中的机构自称、
隐写网址等残留线索，不能据此保证自然语言完全匿名。若材料不足，选无法判断。
两人分别交回原表后，负责人应在任何讨论前运行：

```sh
python -m analysis.blind kappa --batch collector/local/qc --left collector/local/forms/left.csv --right collector/local/forms/right.csv --out collector/local/pre
```

封存 pre/kappa.json 及原表；未加权 κ 分档为 <0.60、[0.60,0.70)、[0.70,0.75)、≥0.75。
单一同类退化时 κ 为 null，仍报一致率。无法判断是独立类别。
第三人只在 pre/disputes.csv 的**副本** decisions.csv 的 grade 列填裁决；
无分歧时照抄空表头。程序核对两份原表及私有映射指纹，不替代人员身份和讨论时间的人工签收。

```sh
python -m analysis.blind final --batch collector/local/qc --left collector/local/forms/left.csv --right collector/local/forms/right.csv --freeze collector/local/pre/kappa.json --decisions collector/local/decisions.csv --out collector/local/final
```

第二阶段才关联网站代理评级，生成 final/qc.json 与 qc.md。以可判 A/B 引用为分母 n，
严格为 A→C/D，宽松为 A/B 页面判定更低。命中 h，另有 u 条不确定引用时，
分别报告仅 U、仅 A/B 不可判、联合（再含账号待补）的保守包络 [h/(n+u),(h+u)/(n+u)]；
假设待定项均有资格、全不错配或全错配，不是置信区间。无分母为 null。不推断采纳或意图。

## 3. 数据充分性

这是全样本引用比例的近似规划，不保证各平台单独达标或平台差异检验功效。
N 为实得 A/B 有效引用，T 为已提问次数，K 为不同题号数，同题跨平台跨轮归一簇。
m=N/K；DEFF=1+(max(1,m)−1)ρ，低于一条时不折减独立样本量。
最低有效引用数 = ceil(1.96² p(1−p) DEFF / d²)。每次实得 N/T 等于
每次去重 A/B 数乘 (1−A/B 损耗率)，已计入死链和零引用，不重复扣损。
Q=ceil(最低有效引用数 × T/N)，补采次数取 max(缺格数,Q−T,0)，不是新增独立题号数。
无有效产出或缺场景时不宣告达标。终判分口径另报按题估计的 observed_rho，
不可估为 null；不会自动修改预设 ρ。扩充题库前须负责人确认并重新冻结。

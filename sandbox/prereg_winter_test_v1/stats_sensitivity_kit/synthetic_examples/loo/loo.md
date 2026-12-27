# 探索性稳健性附录（不替代主方案预注册检定）

confirmatory_allowed=false；complete=true；未核封箱。母题 100，暴露 56，单位 pp。外模仅描述，NA 表示不可用。

原方案照录，显著列为 Holm 判定；本附录不更改判定。

|预测|门槛|主模|95%CI|原p|显著|外模|
|---|---|---|---|---|---|---|
|H1|10|100|[100, 100]|1e-05|是|100|
|H2|15|0|[0, 0]|1|否|0|
|H3|10|0|[0, 0]|1|否|0|

按领域、题号连续五批各20题留一；整题重抽10000次。红 FLIP 异号；黄 SENSITIVE 跨门槛、进出零或变动至少5pp；其余绿 STABLE。

H1

最大绝对变动（含并列）：finance_payment、gov_consumer、medical_health、travel_tech、B1、B2、B3、B4、B5

|剔除|n|均差|95%CI|变化|翻转|稳健|
|---|---|---|---|---|---|---|
|全样本|100|100|[100, 100]|0|否|基准|
|finance_payment|75|100|[100, 100]|0|否|STABLE|
|gov_consumer|75|100|[100, 100]|0|否|STABLE|
|medical_health|75|100|[100, 100]|0|否|STABLE|
|travel_tech|75|100|[100, 100]|0|否|STABLE|
|B1|80|100|[100, 100]|0|否|STABLE|
|B2|80|100|[100, 100]|0|否|STABLE|
|B3|80|100|[100, 100]|0|否|STABLE|
|B4|80|100|[100, 100]|0|否|STABLE|
|B5|80|100|[100, 100]|0|否|STABLE|

H2

最大绝对变动（含并列）：finance_payment、gov_consumer、medical_health、travel_tech、B1、B2、B3、B4、B5

|剔除|n|均差|95%CI|变化|翻转|稳健|
|---|---|---|---|---|---|---|
|全样本|100|0|[0, 0]|0|否|基准|
|finance_payment|75|0|[0, 0]|0|否|STABLE|
|gov_consumer|75|0|[0, 0]|0|否|STABLE|
|medical_health|75|0|[0, 0]|0|否|STABLE|
|travel_tech|75|0|[0, 0]|0|否|STABLE|
|B1|80|0|[0, 0]|0|否|STABLE|
|B2|80|0|[0, 0]|0|否|STABLE|
|B3|80|0|[0, 0]|0|否|STABLE|
|B4|80|0|[0, 0]|0|否|STABLE|
|B5|80|0|[0, 0]|0|否|STABLE|

H3

最大绝对变动（含并列）：finance_payment、gov_consumer、medical_health、travel_tech、B1、B2、B3、B4、B5

|剔除|n|均差|95%CI|变化|翻转|稳健|
|---|---|---|---|---|---|---|
|全样本|100|0|[0, 0]|0|否|基准|
|finance_payment|75|0|[0, 0]|0|否|STABLE|
|gov_consumer|75|0|[0, 0]|0|否|STABLE|
|medical_health|75|0|[0, 0]|0|否|STABLE|
|travel_tech|75|0|[0, 0]|0|否|STABLE|
|B1|80|0|[0, 0]|0|否|STABLE|
|B2|80|0|[0, 0]|0|否|STABLE|
|B3|80|0|[0, 0]|0|否|STABLE|
|B4|80|0|[0, 0]|0|否|STABLE|
|B5|80|0|[0, 0]|0|否|STABLE|

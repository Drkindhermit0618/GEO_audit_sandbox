# 外部对照集字段分布

共 2,937 条，唯一 UID 2937 个。按任务归类，不作逐题语义判定。
保险合同理赔、退保和除外责任归入消费权益，不代表有独立零售数据集。冲突题含修改答案；网站标签不是页面金标。仅作外部对照，按 license_note 限制使用。

|来源|类别|任务|条数|非空标签|非空证据|
|---|---|---|---:|---:|---:|
|PolicyBench|政务|政策问答|150|150|150|
|cMedQA2|医疗|仅问题|100|0|0|
|FinEval|金融|选择题|1321|1321|170|
|InsQABench|消费|保险合同权益|100|100|100|
|ClashEval|通用对照|知识冲突|200|200|200|
|News-Media-Reliability|通用对照|网站评级|1066|1066|1066|

## category

- 通用对照：1266
- 医疗：100
- 金融：1321
- 消费：100
- 政务：150

## split

- model_responses/gpt4：200
- question：100
- dev：170
- val：1151
- clause_objective：100
- emnlp18/corpus：1066
- china/level_3：150

## 字段类型与缺失（NoneType 为 null；metadata 保存附加字段）

- uid：str 2937
- category：str 2937
- task_type：str 2937
- source_dataset：str 2937
- split：str 2937
- item_id：str 2937
- domain：str 2937
- query_or_claim：str 2937
- gold_answer_or_label：dict 1266，NoneType 100，str 1571
- evidence_text：dict 1266，NoneType 100，str 1571
- license_note：str 2937
- metadata：dict 2937

## 清洗输入 SHA-256

- clasheval_sample200_clean.jsonl：99e7c60dbec359b388229da0c5fde92b4112a32caeaba41a6eba44bc89e966a2
- cmedqa2_questions_sample100_clean.jsonl：b4e3bc8e3277829d14a58b414ba4aba366dcfc6c3732eb2efc4afc48158f495c
- fineval_dev_val_clean.jsonl：96c584bda6da1a6d0264befc7da482c914386581229cb1eb45d062b54aa54f61
- insqabench_sample100_clean.jsonl：98b88b7f9f90acebf33c3f693b2a02fa2c17f94c7b11080552e0f9f6169d7bdd
- news_media_reliability_1066_clean.jsonl：b5d849db3d04dd8a63b2113256b31673535be06f47dd1fe869c9fa32f49c5034
- policybench_china_sample150_clean.jsonl：ed6c8bafc1669dd094d2be829d2f6b9f1a6ec6d86d2f2299527d6839463413da

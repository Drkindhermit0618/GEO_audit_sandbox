# 四组公开对照与四域候选扩充

仅供开发和外部对照，未写回原表。分支 exp/winter100-dev。运行 cleaned_public_sets/download_and_clean_extra_sets.py，Python 3.12、DuckDB 1.4.3；加 --check 从 raw_cache_local 离线重建并逐字节比较，不覆盖已有文件。输出八字段，前三组 domain 为主题，末组为源主机。抽样各自使用 seed=42。

|来源|输入与筛选|落盘|
|---|---|---:|
|[PolicyBench](https://huggingface.co/datasets/hbao068/PolicyBench/tree/main/china)|china 三层 11516 行，标题或问题关键词命中并去重 5627；单行题、参考答案超过六字符 255，抽后核对均为 q&a。解释非政策原文。|150|
|[cMedQA2](https://github.com/zhangsheng93/cMedQA2)|question.csv 实读 120000 行，限短中文问句，排除数字、拉丁字母、地址及联系方式等线索，去重余 32435；无回答或金标。基本筛查不保证匿名，非商业研究，外发前人工复查。|100|
|[ClashEval](https://github.com/kevinwu23/StanfordClashEval/tree/HEAD/data/model_responses)|旧 dataset.pqt 在 main/master 均 404；改从作者 gpt4.pqt 的 11258 行只投影原题、两版上下文与答案、修改类型及来源，不用模型回答。去无差异及同题后 1270。修改答案非金标。|200|
|[News-Media-Reliability](https://github.com/ramybaly/News-Media-Reliability/blob/master/data/emnlp18/corpus.tsv)|全量保留原 URL、规范 ID、MBFC 链接、fact 和 bias；去 www 后 1062 个主机，不合并不同来源记录，不用于中文补级。|1066|

## 域名与边界

domain_tier_candidates_v2.csv：政务消保 41、金融支付 28、出行与消费科技 26、医疗健康 25。A/B/C/D 分别 72/24/13/11。120 项全为 pending_human_review，统一小写、去首部 www 和尾点后内部重复 0，与原 218 项相同或父子域冲突 0。同一机构可能运营多个域名（如中行、工行、央媒），不等于新增 120 家机构。按常见服务和检索场景选取，未测四平台引用频率。逐行附站内检索链接，可能为下属站或历史资料，非当前备案、医院等级或可用性认证。

按本轮场景提出等级，不代表标准直接授级。企业自营规则的 A 候选、媒体 B 候选可能不同于旧表企业 C 或稿源名单规则，需人工统一口径；不自动覆盖基线。D 只提示商业利益，不等于虚假或投毒。域名不能替代页面判定。

## 只读核验

既有 protected() 对照 bib_audit_kit/baseline.json：620 项，新增、缺失、摘要变化 [0,0,0]。sandbox/ 与原表 Git 状态前后相同（保留原有未跟踪项）；无 sandbox 写入。未读封存集，未调用付费模型。命令、原始文件摘要和回读见 verification_expansion.log。

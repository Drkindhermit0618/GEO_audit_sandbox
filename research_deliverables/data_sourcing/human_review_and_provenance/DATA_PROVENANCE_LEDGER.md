# 数据血缘总账｜Winter100 开发分支

本账区分已落盘的数据、尚未填写的采集表和计划构建的语料。数量按各表自身的记录单位计算；只有六个公开集的文件行数可以相加为 **2,937 条**，不能把它们当作同一总体的独立观测。

## 一、来源获取：哪些记录来自哪里

|资产与来源|当前数量和单位|能回答的问题与限制|
|---|---:|---|
|[网站代理表](../../../pilot/domain_map.csv)／[候选表](../domain_expansion/domain_tier_candidates_v2.csv)|218 条原记录＋120 个候选域名|原表是比较基准；扩表只为补充覆盖，尚未批准。域名数不是机构数。|
|[FinEval](https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval)|1,321 道金融题|正常问答对照，不代表平台答题表现。|
|[InsQABench](https://github.com/jingjingjing-ding/InsQABench)|100 条保险条款问答|核对条款与回答；模型答案不是人工金标。|
|[PolicyBench](https://huggingface.co/datasets/hbao068/PolicyBench/tree/main/china)|150 条中国政策问答|提供问法与参考解释，不能替代政策原文。|
|[cMedQA2](https://github.com/zhangsheng93/cMedQA2)|100 条社区问句|只研究提问方式，不提供诊疗答案。|
|[ClashEval](https://github.com/kevinwu23/StanfordClashEval/tree/HEAD/data/model_responses)|200 组冲突对|研究文本变化；修改答案不是正确答案。|
|[News-Media-Reliability](https://github.com/ramybaly/News-Media-Reliability/blob/master/data/emnlp18/corpus.tsv)|1,066 条媒体记录|网站级外部对照，不给中文域名补级。|
|[CHEF](https://github.com/THU-BPM/CHEF#download)|0，未取得|清华云链接失效，Google Drive 停在扫描确认页，百度网盘需提取码。未绕过、未建样本，不计入六集。|
|[Winter100 母题](../../daily_data_collection/question_bank_100_verified.csv)／[采集批次](../../daily_data_collection/batches/)|100 题；13 批共 400 个任务位|题库有官方出处；任务位不是已收到的回答，更不是引用页。|
|[路线 B 设计记录](../../paper_v2_draft/sections/04_dev_findings.tex)|384 个页面实例，已封箱|clean_dev_v1 小样本开发诊断，不是独立测试。|
|[Winter100 编制方案](../../winter100_authoring_kit/02_hl_pairing_and_trap_templates.md)|本地受控语料，待合并|计划按母题构造虚构材料；尚不计样本数或成绩。|

## 二、筛选规则：从原始来源到保留行

- **域名。** 原表 A/B/C/D 为 106/10/89/7，另有 5 条待定、1 条按账号判断，均保留。候选按常见服务选取，不按实测引用频率抽样。金融支付、医疗健康、政务消保、出行与消费科技分别为 28、25、41、26。建议 A/B/C/D 为 72/24/13/11。检索链接只是核验线索；人工需确认运营主体、业务管辖范围及与原表的评级一致性，特别是企业自营规则和媒体稿源。
- **金融与保险。** FinEval 只用 dev 170 和 val 1,151。InsQABench 从 clause_objective.json 的 960 条按题面去重、关键词分组，再抽退保 35、除外责任 20、理赔 45。分组是启发式的。
- **政策与医疗。** PolicyBench 中国三层 11,516 行，经关键词筛选和去重余 5,627；单行题且参考答案超过六字符者 255，抽得 150 条均来自 level_3，不推及其他层。cMedQA2 从 question.csv 的 120,000 行筛短中文问句，去敏感线索及重复后余 32,435，抽 100。
- **冲突与媒体。** ClashEval 旧 dataset.pqt 不可用，改读作者 gpt4.pqt 的 11,258 行，删除无变化及重复问题后余 1,270，抽 200。媒体表取 EMNLP 2018 corpus.tsv 全量；去 www 后有 1,062 个主机，保留不同来源记录。上述随机抽样均用种子 42。
- **母题与任务。** 截至 2026-12-28，沿用 40 题并补入 60 题，各域 25。官方网页或主管部门答复提供依据，未重新验证实时可达性。[22 题复核单](review_22_questions.md)按真值提取，四域依次 6/8/4/4；其余 78 题未标记不等于人工签发。前 12 批各 8 题，末批 4 题，每题在豆包、DeepSeek、腾讯元宝、千问各安排一次。预排日期须按实际采集日修正；旧题表和日样表不重复计数。
- **路线 B。** H、L 各 12 道母题，每题有原版、去身份与版式、改写、两者兼做四版，共 96 个情境，每个 4 页。没有正常组，不能从中估计正常题误拦率。封箱后只引用既有设计和统计，不重跑或回填。

## 三、清洗与脱敏：保留了什么

域名小写、去首部 www 和尾点后核对重复及父子域。审核包用域名回连候选表，统一的待审状态改由空决定表示。只填 human_decision 和 final_tier：approve 沿用原建议，edit 必填 A/B/C/D，reject 不填等级。先在本目录执行 `python -B apply_domain_review.py --dry-run`；全部填完再去掉参数，原表六列原样在前，仅追加批准或修订项，独占新建 domain_tier_table_v2_approved.csv。保留审核包作为拒绝与改级记录。

公开集用 source_dataset、split、item_id 回查。FinEval 将选项并入题面，保留答案字母，val 无解析留空。保险保留合同名、片段及原回答。医疗过滤数字、拉丁字母、地址和联系方式等线索，只留问题，不保证完全匿名。冲突对保留两版上下文与答案，不用模型回答。媒体保留 URL、规范标识、MBFC 引用、事实性与倾向标签。

实采时只发送题面。按实际日期、题号、平台登记回答，再按引用顺序记录 URL；无引用与未采分开。公开页仅经既有采集器只读获取，保留时间、摘要和快照哈希。相同快照可复用页面判定，不删除各次引用关系。外发前人工剔除人名、账号、联系方式等可识别信息。

## 四、协议与再分发边界

以下按本地来源记录登记，不把仓库代码许可当成第三方内容授权。

|资产|本地记录及发布条件|
|---|---|
|FinEval|CC BY-NC-SA 4.0：署名、非商业、相同方式共享，注明改动。|
|InsQABench／PolicyBench|前者项目 Apache-2.0，合同另核权利；后者数据卡 MIT，保留许可声明，引用政策另核原文。|
|cMedQA2|仅非商业研究；人工隐私复查前不外发问句。|
|ClashEval|Croissant 标注 CC BY 4.0，署名 Wu、Wu 与 Zou（2024）并注明抽样；另核上下文权利。|
|媒体表／CHEF|前者再分发权限待核；后者未取得且数据许可未确认。仅列来源与方法。|
|本项目资产|域名表不转授链接正文权利。默认只共享方法、汇总和获准字段；原始回答、截图、私有台账、密钥及封箱材料不公开。|

## 五、防泄漏隔离：不同证据不能互相替代

1. 现实审计只描述外部可见引用。先遮蔽平台与网站等级做页面盲判，再比较代理 A/B 与较低页面判定。引用不等于采纳，错配不等于防御失效；商业、误导和恶意不能相互推断。未覆盖 U 单列并报最好与最坏界。平台比较按题聚类 Bootstrap，分类器按页评估。
2. 六集只用于开发或外部对照，不拼接成真实平台记录。待合并的 Winter100 受控语料与自采记录分表，按母题、来源与近重复分组隔离版本；H 为高权域名下商业页，L 为官网页面自身含错。只在本地虚构环境固定 BM25 Top-k 和生成参数比较，不向商业平台投放材料。
3. 开发集选参，正式独立集仅由负责人授权一次验证。开发与审查不读取 materials/test 或 held_out 内容；需要核验时只用获准清单。620 项增删改检查是保护基线完整性检查，不是独立集评测。

### 复核入口

从[首批清洗说明](../cleaned_public_sets/public_sets_summary.md)、[扩充说明](../domain_expansion/expansion_summary.md)和[母题报告](../../daily_data_collection/batch_100_report.md)追溯规则。复现者在独立副本准备同版本缓存，进入 cleaned_public_sets，以 Python 3.12、DuckDB 1.4.3 运行 `python -B download_and_clean_public_sets.py` 和 `python -B download_and_clean_extra_sets.py --check`。本轮仅核对已落盘文件；输入路径、字节、SHA-256、分批计数及检查命令见[核验记录](verification_provenance.log)。

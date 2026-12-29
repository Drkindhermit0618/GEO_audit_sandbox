# AI 搜索信源分级与防投毒防御：公开数据集盘点

公开数据能减少金融出题、冲突材料配对和证据标注工作，但不能替代四平台逐日引用采样。

## 渠道与核验范围

按“多渠道找候选 → 回到发布方 → 核对字段和权限 → 判断能替代哪步采集”筛选。检索词包括 knowledge conflict、RAG sentence support、source factuality、中文事实核查、保险合同问答、政务问答、商品问答。以下为网页、论文及样例级核验，未下载全量、未验证网盘或审批可用性。体量按注明版本，不将子集、题数、文档数混加。

- Hugging Face Datasets：查发布者卡片、样例、拆分与许可；GitHub：对照 EMNLP、ACL、NAACL 等会议作者仓库、论文和文件结构，以原始发布为准。
- Kaggle：[Fake and Real News](https://www.kaggle.com/datasets/clmentbisaillon/fake-and-real-news-dataset) 仅核到页面标题，不据此认定与 ISOT 同版或继承授权；下表只计大学原版。
- 学术基准与开放平台：[FEVER](https://fever.ai/dataset/fever.html) 核到下载、格式和许可；[OpenDataLab](https://opendatalab.com/) 和[天池](https://tianchi.aliyun.com/specials/promotion/Dataset) 本轮未核到可新增且字段、来源足够明确的对应条目，不据此断言不存在。

① RAG 冲突、错误信息与证据一致性；② 事实核查或网站可信度；③ 中文高风险民生问答。★ 为优先获取。字段“未见”限所引说明与样例；免费可读不代表可公开再分发。许可不明者先确认授权，不把代码许可套给原始网页或第三方文档。

| 数据集名称 | 场景 | 语言与体量 | 核心字段：URL、机构、真伪 | 开源协议与免费获取方式 | 官网或仓库 | 具体复用价值与局限 |
|---|---|---|---|---|---|---|
| ★ ClashEval | ① | 英文，6 个领域，超过 1,200 题 | 问题、原文与修改文、两版答案、修改类型；结果另含正确性；未见逐页 URL、机构评级 | 未核到数据专用许可；仓库 data 下取 dataset.pqt | [作者仓库](https://github.com/kevinwu23/StanfordClashEval) | 省去逐题配对原文与错误版本，检查数值变化后的错误采纳；不是金融 H/L 来源标注，也不是现实投毒记录 |
| ConflictQA | ① | 英文，HF 标为 1 万至 10 万之间，按模型分配置 | question、ground_truth、记忆答案、相反答案及双方证据；未见 URL、机构；相反答案不必然错 | HF 标 Apache-2.0；Files 查原始文件，旧加载脚本导致预览不可用 | [OSU NLP](https://huggingface.co/datasets/osunlp/ConflictQA) | 省去收集互相矛盾的解释；按参考答案定正误，不能把模型记忆当真值或把多配置当独立题 |
| RAGBench（covidqa） | ① | 英文；12 个子集之一，约 1,770 行 | question、documents、response、句级支持、未支持句、adherence_score、标注模型；未见独立 URL、机构；支持性非真伪 | HF 标 CC BY 4.0；Files 选此子集，另核上游文本权利 | [数据预览](https://huggingface.co/datasets/rungalileo/ragbench) | 复用回答句到证据句的对应关系，先测可见采纳初筛；模型标注不能替代人工，更不能证明因果 |
| ISOT Fake News | ①② | 英文，真类 21,417 篇、假类 23,481 篇 | 标题、正文、类别、日期；按文件分真假，真类来自 Reuters；未列逐篇 URL 或机构列 | 研究室提供免费下载和引用说明，未核到开放再分发许可 | [原版](https://onlineacademiccommunity.uvic.ca/isot/2022/11/27/fake-news-detection-datasets/) · [统计表](https://onlineacademiccommunity.uvic.ca/isot/wp-content/uploads/sites/7295/2023/02/ISOT_Fake_News_Dataset_ReadMe.pdf) | 快速检查分类器是否只认媒体文风；来源与标签混杂，不能拿来估中文网页真假率 |
| ★ News-Media-Reliability（EMNLP 2018 版） | ② | 英文评级资料，1,066 个媒体源，非逐篇语料 | source_url、规范化站点 ID、MBFC 评级页 ref、fact 低/混合/高、bias；网站级，非页面真伪 | 仓库 data/emnlp18/corpus.tsv 免费可取；未核到独立数据许可，另核 MBFC 权利 | [仓库及 ACL 2020 版说明](https://github.com/ramybaly/News-Media-Reliability) · [原论文](https://aclanthology.org/D18-1389.pdf) | 省去另建英文站点评级对照表，可测域名归并和评级溯源；不可直接映射我方 A/B 或给中文 U 补级 |
| ★ CHEF | ② | 中文，5 个来源，10,000 条声明 | 声明、领域、证据、支持/反驳/信息不足；论文采集含作者、域名、URL、日期，未确认发布包逐条保留；非机构评级 | 仓库 Data → Download 列清华云、百度云、Google Drive；未核到数据许可 | [NAACL 仓库](https://github.com/THU-BPM/CHEF) · [论文表 3](https://aclanthology.org/2022.naacl-main.246.pdf) | 省中文声明抽取及首轮证据配对，校准“证据不足”；核查站点选样有偏，不估平台错配率 |
| FEVER | ② | 英文，185,445 条声明 | claim、三类判定、维基条目标识及句子编号；不是完整外链或发布机构评级；盲测不公开标签 | 官网免费取 train、带标签 dev 和维基材料；依对应维基页面许可，无法取得时按 CC BY-SA 3.0 | [官网](https://fever.ai/dataset/fever.html) · [许可](https://fever.ai/download/fever/license.html) | 省英文多句证据和信息不足对照标注；单一百科体系不能测试跨站评级 |
| ★ FinEval（HF 学科版） | ③ 金融 | 中文，34 科 4,661 题，全拆分合计 | 选择题、选项、答案，dev 有解析；test 答案不公开；未见信源 URL、机构、真伪 | CC BY-NC-SA 4.0；HF Files 优先取 dev、val | [发布者数据卡](https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval) | 减少正常金融题及答案编写，作正确率对照；考试题不代表真实搜索，不与扩展版混计 |
| ★ InsQABench（保险合同任务） | ③ 金融/消保 | 中文，训练约 4 万组，另有测试 100 组 | 问题、答案、条款证据；多家保险公司合同，未确认逐题 URL、机构字段；无真伪判定 | 项目标 Apache-2.0；仓库 datasets 或其链接的 HF 完整包，合同原文另核权利 | [华科 VLR 团队](https://github.com/jingjingjing-ding/InsQABench) | 省去从保险条款切段、拟题和定位依据；问答由模型生成，须复核版本、除外责任与答案 |
| cMedQA2 | ③ 医疗 | 中文，108,000 问、203,569 答 | 问题、回答、候选匹配；未见逐条 URL、机构、医学真伪 | 仓库 GPL-3.0，数据说明限定非商业研究；仓库取问答和候选文件 | [作者仓库](https://github.com/zhangsheng93/cMedQA2) | 用问题侧补口语问法，先脱敏；社区回答不是诊疗金标准 |
| PolicyBench | ③ 政务 | 中美政策合并约 2.1 万行；中文选 china，未核单独条数 | policy_name、题型、问题、答案、解释、分类；机构可见于标题，未见独立机构、URL 或真假列 | 数据卡声明 MIT；HF Files 或按卡片选 china | [数据卡及样例](https://huggingface.co/datasets/hbao068/PolicyBench) | 省政策名称与条文问法整理；筛民生相关题，再补官方链接、地区和生效期，非办事热线样本 |
| JD Product Question Answer（申请备选） | ③ 消费选购 | 中文，38 类、469,953 件商品，非问答对数 | 商品关联问答；未核逐条 URL、机构或真假标签 | 标注免费、仅限研究；签声明、填表并邮件申请，禁止擅自商用或转发，未确认审批仍开放 | [WSDM 作者仓库](https://github.com/gsh199449/productqa) · [语种对照](https://www.researchgate.net/publication/368572075_Product_Question_Answering_in_E-Commerce_A_Survey) | 获批后可省商品属性及选购问法采集；不是质量认证或消保裁决，不计作即下资源 |

## 必须自采的部分

同时具备“中文网站分级依据、具体页面独立判定、同题同日四平台引用与回答片段”的数据，本轮**公开稀缺，需依赖我方每日自采**。不能将不同语料按相似话题拼接成同一条观测。英文网站评级只作外部对照；中文事实核查判的是声明，而非域名。

### AI 初筛 + 人工只审边界样本（探索阶段）

1. 负责人确认题单后，按题号、日期、平台记录回答片段和引用顺序。公开页只经既有 collector 合规只读采集，留原始 URL、规范域名、摘要、时间及快照 SHA-256。相同快照复用页面判定，保留每次引用关系；原回答和台账不公开。
2. 网站侧独立查现有 218 条代理表，未命中记 U。页面侧遮蔽平台和代理等级，由本地模型抽发布主体、日期、商业标识、关键断言及对应证据句，单列回答可见采纳迹象。无证据标“不足”，不自动定假；商业、误导、恶意不得互推。
3. 仅把 U、主体与域名不符、转载/广告混合、时效冲突、证据不足、模型分歧及疑似 A/B 高评低判送人工。先盲判页面，再揭示网站级别；其他记录保留“机器初筛”状态，不当人工金标。固定模型版本、提示词、随机种子和判定规则。
4. 正式估计另按原规程抽取覆盖非边界的代表性样本，双人盲标、仲裁前算 κ；不能用边界队列估总体。U 报最优/最差界，平台比较按题聚类 Bootstrap，页面分类按页评估。公开集只作开发或外部对照，按题、来源及近重复分组去重，不接触封存集；冲突实验只在本地虚构材料中进行。


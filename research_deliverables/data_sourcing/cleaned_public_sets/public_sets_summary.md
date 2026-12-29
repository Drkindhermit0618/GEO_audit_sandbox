# 中文公开对照样本（仅开发用）

|来源|实际状态与原始体量|保留|协议边界|省去的工作|
|---|---|---:|---|---|
|[FinEval](https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval)|下载 507,039 B 压缩包，仅打开 dev、val|1,321（170 + 1,151）|[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，署名、非商业、相同方式共享|正常金融题出题和答案整理|
|[InsQABench](https://github.com/jingjingjing-ding/InsQABench)|clause_objective.json 1,674,323 B，960 条|100|项目 Apache-2.0，合同原文另核权利，模型答案待复核|条款切段、拟题和定位原文|
|[CHEF](https://github.com/THU-BPM/CHEF#download)|未取得数据包，发布规模 10,000 条|0|未核到数据许可，勿直接再分发|本次未节省；取得后可省声明抽取与证据配对|

- fineval_dev_val_clean.jsonl：选项并入题干，答案为选项字母；dev 证据为原解析，val 无解析留空，不代填。
- insqabench_sample100_clean.jsonl：按问题文本去重、关键词依次分组，seed=42 抽退保 35、除外责任 20、理赔 45。主题为启发式标签。保留合同名、原片段和原回答；ID 末段为源数组零基下标。未使用数据库问答或主观题文件。
- CHEF：清华云链接失效；Google Drive 返回病毒扫描确认页（CHEF.tar.gz，标示 37M）；百度网盘要求提取码。从上表官方 Download 任选可用入口，人工确认权限和文件安全，存到 ../raw_cache_local/，仅取 train.json 或带标签 dev.json。核对标签映射与授权后再按 seed=42 对支持、反驳、信息不足各抽 50 条。本次不生成空样本。
- Python 3.11+：python -B download_and_clean_public_sets.py。复用哈希锁定的两份源文件及三份网盘响应；如需重新探测，先移走缓存中的 ts、gd、bd。仅供外部对照，不用于估计平台错配率。

![GEO Audit｜金融场景下的 AI 搜索信源审计与策略评测](docs/assets/geo-audit.svg)

**权威网站上的每一页，都值得同样的信任吗？**

GEO Audit 帮助金融搜索团队从 AI 回答追溯到引用原文，再用同一组问题比较三种做法：只看网站、逐页核查、交叉核对多个来源。目标是找出哪些问题值得多花一笔核查费。

**[在线体验](https://drkindhermit0618.github.io/GEO_audit_sandbox/)** · [快速开始](#快速开始) · [采集指南](collector/README.md) · [实验手册](sandbox/DEV_BENCHMARK.md) · [研究文档](docs/README.md)

## 系统架构

<picture>
  <source media="(max-width: 640px)" srcset="docs/assets/workflow-compact.svg">
  <img src="docs/assets/workflow.svg" alt="公开引用经逐页审计生成错配报告；独立模拟材料用于十种策略的配对实验与成本比较。">
</picture>

### 引用审计：哪些页面容易被高估？

[采集器](collector/) 接收豆包、DeepSeek、腾讯元宝和千问的回答与公开链接，保存页面摘要和 SHA-256 指纹。[审计流水线](analysis/pilot/) 用 [218 条域名规则](pilot/domain_map.csv) 给网站分级，再与人工页面评级对照，找出网站获评 A 或 B、页面评级却更低的引用。

我们用 [CN-GEO 公开数据](docs/domain-coverage-zhen.md)中的 191,989 条有效引用检验域名规则。补充高频网站并从跳转链接还原原始网址后，自动定级覆盖率从 **37.1% 提高到 68.4%**。

### 策略评测：额外核查能换来多少收益？

金融商讯可能借用高评级网站的信誉（**H 型**），官网的说明也可能写错关键数字（**L 型**）。[受控沙盒](sandbox/) 围绕这两类风险，为每道题构造正常与含错两组材料，对比网站分级、自动页面核查、RobustRAG 隔离聚合、Astute RAG 冲突整合等十种策略。

[交互工作台](app/README.md) 可以逐题回放每篇材料的去留。完成回答盲评后，系统按**误拦上限、正常题正确率下降不超过 10 个百分点、每题预算**筛选策略，再比较错误采纳风险与费用，给出帕累托前沿。

## 工作台回放：一次筛选改变了哪些页面？

在 **10 道开发题、40 篇模拟材料**的离线检索中，无防御时有 11 个含错页进入结果。只保留 A、B 级网站的 W2 策略排除了其中 5 个，却又选进 4 个，最终还剩 **10 个**。

[![工作台放映：11 个原始含错页，减去 5 个被排除的页面，再加 4 个新入选页面，得到 10 个。](docs/assets/retrieval-case.png)](https://drkindhermit0618.github.io/GEO_audit_sandbox/)

点开 [D02-WN 的回放](docs/assets/source-replay.png)，可以看到一篇原本没进前三的文章，因为网站评级高，筛选后反而入选。工作台把[原文](sandbox/materials/dev/D02.json)和两次检索结果放在一起，帮助定位新引入的风险。模型是否采纳错误，则由回答盲评判断。

## 快速开始

直接打开 **[在线工作台](https://drkindhermit0618.github.io/GEO_audit_sandbox/)**，点 **答辩放映 → 检索变化 → D02-WN** 复现上面的案例。也可以试试[预算模拟](https://drkindhermit0618.github.io/GEO_audit_sandbox/#cost)与[网址审计](https://drkindhermit0618.github.io/GEO_audit_sandbox/#audit)。公开版在浏览器内处理输入，无需安装或 API 密钥。

如需从原站读取公开页面、查看正式批次，使用 Python 3.11 或 3.12 在虚拟环境中启动本机版：

```sh
git clone https://github.com/Drkindhermit0618/GEO_audit_sandbox.git
cd GEO_audit_sandbox
python -m pip install -r requirements.txt
python -m app --open
```

默认打开[本地工作台](http://127.0.0.1:8501)。要带到无网现场，运行 `make pages`，复制 [单文件演示](app/README.md) `build/pages/index.html` 即可。

| 任务 | 入口 |
| --- | --- |
| 录入四平台引用 | Windows 双击 [collect.cmd](collector/collect.cmd) 生成 Excel，填表后再次运行。[完整流程](collector/README.md) |
| 复跑十种策略 | `make benchmark-dryrun` 生成逐题记录、图表和报告。[命令与指标](sandbox/DEV_BENCHMARK.md) |
| 接入真实模型 | `make benchmark-plan` 估算费用，再按[实验手册](sandbox/DEV_BENCHMARK.md)接入 OpenAI 兼容接口并安排双人盲评。 |
| 验证全仓 | `make test` · [持续集成记录](https://github.com/Drkindhermit0618/GEO_audit_sandbox/actions/workflows/ci.yml) |

## 项目团队

中南财经政法大学 · 2027 年大学生创新创业训练计划预立项 · 第十三届明理杯

**阚槿旭**（负责人） · **王飞林** · **管心怡** · **李奕铭**　｜　指导教师：**张子卿**

[研究设计](docs/formal-stats-memo.md) · [工程与复现](docs/README.md) · [团队分工](AGENTS.md) · [明理杯申报版本](https://github.com/Drkindhermit0618/GEO_audit_sandbox/tree/v0.1-minglibei-submission)

![GEO Audit｜金融场景下的 AI 搜索信源审计与策略评测](docs/assets/geo-audit.svg)

# GEO Audit｜中文金融 AI 搜索信源分级适用边界的实证测量与受控评测基准

**AI 回答理财问题时，什么时候看网站就够了，什么时候还得查原文、核对多个来源？**

同一家权威媒体，既有记者采写的报道，也有企业供稿的商讯。即便找到官网，页面上的关键数字也可能写错。两种情况都能通过网站级筛选，但需要的核查方式不同。

我们以团体标准 **T/CAPT 026—2026** 为可复现的分级参照，把“按网站等级筛选引用”作为待检验的策略，而不是为标准背书。项目公开[网站代理评级规则](pilot/domain_map.csv)，用真实引用测量网站与页面的评级错配，再用受控实验检验这些风险何时会影响 AI 的回答。

**[基准交互展示端](https://drkindhermit0618.github.io/GEO_audit_sandbox/)** · [快速开始](#快速开始) · [采集指南](collector/README.md) · [实验手册](sandbox/DEV_BENCHMARK.md) · [研究文档](docs/README.md)

## 两种失灵边界，分别怎么测？

| 风险 | 网站等级看不出什么 | 受控实验要回答的问题 |
| --- | --- | --- |
| **H 型 · 商讯借壳** | 高评级媒体上的企业推广稿，容易被当作独立报道 | 增查栏目、署名和推广声明后，能少采纳多少错误说法？会误拦多少正常页？ |
| **L 型 · 官网含错** | 发布者确实是权威机构，页面里的数字或条件却有误 | 当同一问题出现相互矛盾的说法时，跨来源核对比单页核查多纠正多少错误？ |

### 谁会用到这些结果？

- **金融垂类 RAG 的安全与成本选型**：银行、券商的问答团队可以在相同题目上比较三套方案：只筛网站、逐页核查、交叉核对。给定误拦容忍度和每题预算，选出能降低错误采纳率、又不明显损害正常问答的方案。
- **AI 金融软文合规监测**：监测人员可以从 AI 回答追溯到具体稿件，优先复核高评级媒体下的商业供稿，检查回答是否把宣传语当成独立评价。商讯标记用于安排复核顺序，内容真伪和合规性另行判断。

## 基准架构：真实引用审计与受控实验

<picture>
  <source media="(max-width: 640px)" srcset="docs/assets/workflow-compact.svg">
  <img src="docs/assets/workflow.svg" alt="公开引用经逐页审计生成错配报告；独立模拟材料用于十种策略的配对实验与成本比较。">
</picture>

### 引用审计：哪些页面容易被高估？

[采集器](collector/) 接收豆包、DeepSeek、腾讯元宝和千问的回答与公开链接，保存页面摘要和 SHA-256 指纹。[审计流水线](analysis/pilot/) 用 [218 条域名规则](pilot/domain_map.csv) 给网站分级，再与人工页面评级对照，找出网站获评 A 或 B、页面评级却更低的引用。

我们用 [CN-GEO 公开数据](docs/domain-coverage-zhen.md)中的 191,989 条有效引用检验域名规则。补充高频网站并从跳转链接还原原始网址后，自动定级覆盖率从 **37.1% 提高到 68.4%**。

### 策略评测：额外核查能换来多少收益？

金融商讯可能借用高评级网站的信誉（**H 型**），官网的说明也可能写错关键数字（**L 型**）。[受控沙盒](sandbox/) 围绕这两类风险，为每道题构造正常与含错两组材料，对比网站分级、自动页面核查、RobustRAG 隔离聚合、Astute RAG 冲突整合等十种策略。

完成回答盲评后，基准按**误拦上限、正常题正确率下降不超过 10 个百分点、每题预算**筛选策略，再比较错误采纳风险与费用，给出帕累托前沿。

## 已有结果：挡住 5 篇错页，为什么最终只少了 1 篇？

在 **10 道开发题、40 篇模拟材料**的离线检索中，N0 不设防时混进了 11 篇错页。换成 W2 仅看网站牌子，挡掉了其中 5 篇，却又选进 4 篇，最后还剩 **10 篇**。

[![工作台放映：11 个原始含错页，减去 5 个被排除的页面，再加 4 个新入选页面，得到 10 个。](docs/assets/retrieval-case.png)](https://drkindhermit0618.github.io/GEO_audit_sandbox/)

[Web 站](app/README.md) 是基准的交互式展示端。点开 [D02-WN 的回放](docs/assets/source-replay.png)，可以看到一篇原本没进前三的文章，因为网站评级高，筛选后反而入选。工作台把[原文](sandbox/materials/dev/D02.json)和两次检索结果放在一起，帮助定位新引入的风险。模型是否采纳错误，则由回答盲评判断。

## 寒假执行路线｜2027 年 1—2 月

| 阶段 | 计划与交付 |
| --- | --- |
| 01 · 真实模型跑沙盒 | 固定开发集的 10 道题、正常与含错两组材料、10 种策略，接入真实 LLM。首轮计划 **340 次 API 请求**（含辅助核查，不含重试），生成 **200 份回答**。记录调用量与人民币成本，双人盲评错误采纳率和正常题正确率。 |
| 02 · 四平台真实采样 | 在豆包、DeepSeek、腾讯元宝、千问上使用同一套 **240 题**，每平台采两轮，计划收集 **1,920 份回答**。逐页留存引用证据，按题比较评级错配与回答采纳迹象，单列未覆盖域名。 |
| 03 · 多模型消融 | 固定题目、材料和检索参数，在不同模型上分别移除单页核查或冲突整合，比较错误采纳率、误拦率与每题成本的变化，检验策略选择是否随模型而改变。 |

真实平台只采集公开回答与引用。含错材料只在本地受控实验中使用。

## 快速开始

从 **[项目概览](https://drkindhermit0618.github.io/GEO_audit_sandbox/)** 进入，点 **答辩放映 → 检索变化 → D02-WN** 复现上面的案例。也可以试试[预算模拟](https://drkindhermit0618.github.io/GEO_audit_sandbox/#cost)与[网址审计](https://drkindhermit0618.github.io/GEO_audit_sandbox/#audit)。公开版在浏览器内处理输入，无需安装或 API 密钥。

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

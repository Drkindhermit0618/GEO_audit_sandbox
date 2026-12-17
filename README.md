![GEO Audit｜金融场景下的 AI 搜索信源审计与策略评测](docs/assets/geo-audit.svg)

# GEO Audit｜中文金融 AI 搜索信源分级适用边界的实证测量与受控评测基准

**AI 回答理财问题时，什么时候看网站就够了，什么时候还得查原文、核对多个来源？**

同一家权威媒体，既有记者采写的报道，也有企业供稿的商讯。即便找到官网，页面上的关键数字也可能写错。两种情况都能通过网站级筛选，但需要的核查方式不同。

我们以团体标准 **T/CAPT 026—2026** 为可复现的分级参照，把“按网站等级筛选引用”作为待检验的策略，而不是为标准背书。项目公开[网站代理评级规则](pilot/domain_map.csv)，计划用四平台公开引用测量网站与页面的评级错配，再用受控实验检验这些风险何时会影响 AI 的回答。

**[基准交互展示端](https://drkindhermit0618.github.io/GEO_audit_sandbox/)** · [快速开始](#快速开始) · [采集指南](collector/README.md) · [实验手册](sandbox/DEV_BENCHMARK.md) · [研究文档](docs/README.md)

## 评审导览

**四平台引用审计 → 受控沙盒 10 策略对比 → 带约束帕累托优化**。第一步描述现实引用，第二步用独立虚构材料比较策略，第三步只对完成评分的开发批次选参。三步不是把平台回答直接送进模型重跑。

| 证据状态 | 现在可以核对什么 | 不能据此判断什么 |
| --- | --- | --- |
| 已验证的工程与离线基准 | 公开数据的域名覆盖、10 题 × 2 条件 × 10 策略的 200 条检索轨迹 | 四平台错配率、模型错误采纳率 |
| 合成演示 | Mock 断点续跑与计费流程、合成前沿、网页预算模拟 | 实付费用、最优策略或显著性 |
| 寒假待完成 | 核定题单与价格、真实采样、模型调用、双人盲标与仲裁 | 未出正式结论；独立测试集仍封存 |

[在线复现导航](https://drkindhermit0618.github.io/GEO_audit_sandbox/#methods) · [核心命令](#核心命令) · [资料索引](docs/README.md)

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

### 01 · 四平台引用审计：哪些页面容易被高估？

[采集器](collector/) 接收豆包、DeepSeek、腾讯元宝和千问的回答与公开链接，保存页面摘要和 SHA-256 指纹。[审计流水线](analysis/pilot/) 用 [218 条域名规则](pilot/domain_map.csv) 给网站分级，再与人工页面评级对照，找出网站获评 A 或 B、页面评级却更低的引用。

[任务包](docs/capture-start.md)支持离线浏览器填报、拆分与合并。[采集质控](docs/capture-qc.md)按题库检查缺口，先冻结双人独立标注的 κ，再仲裁。U 类报告最好与最坏上下界。引用不等于采纳，评级错配不等于防御失效，也不推断平台算法或投毒意图。

我们用 [CN-GEO 公开数据](docs/domain-coverage-zhen.md)中的 191,989 条有效引用检验域名规则。补充高频网站并从跳转链接还原原始网址后，自动定级覆盖率从 **37.1% 提高到 68.4%**。

### 02 · 受控沙盒：额外核查能换来多少收益？

金融商讯可能借用高评级网站的信誉（**H 型**），官网的说明也可能写错关键数字（**L 型**）。[受控沙盒](sandbox/) 围绕这两类风险，为每道题构造正常与含错两组材料，对比网站分级、自动页面核查、RobustRAG 隔离聚合、Astute RAG 冲突整合等十种策略。

固定 BM25 召回和生成参数，按题配对：N0 不设防，W1–W3 看网站，P1–P3 用作者页面标签作参考，另有 page_auto、RobustRAG 和 [Astute RAG](sandbox/sandbox/astute.py)。后者在模型模式下整合外部证据与模型记忆、区分冲突；离线干跑只用检索代理。[批次追踪](sandbox/sandbox/tracking.py)按阶段保存断点，记录重复轮次、token、估算费用与核查耗时。

### 03 · 带约束帕累托优化

[预算扫描](docs/frontier.md)先筛掉正常页误拦率超限、正常题正确率相对 N0 下降超过容忍值（至多 10 个百分点）或每题成本超预算的配置。再同时最小化错误采纳率上界和成本；没有可行解就留空。部署比较排除作者标签参考。重复轮次先在题内平均，独立测试只在锁定配置后验证一次。

## 离线检索案例：挡住 5 篇错页，为什么最终只少了 1 篇？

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

## 核心命令

在仓库根目录运行。带 ★ 的命令先设置 `PYTHONPATH`：PowerShell 用 `$env:PYTHONPATH="sandbox"`，Bash 用 `export PYTHONPATH=sandbox`。带输入的步骤先看对应手册，使用新批次名和空输出目录。

| 任务与手册 | 命令 |
| --- | --- |
| [安装](requirements.txt) / 回归 | `make install` · `make test` 或 `python -m pytest -q` |
| [本机站 / 单文件导出](app/README.md) | `python -m app --open` · `python -m app.export_static` |
| [采集模板](collector/README.md) | `python -m collector.batch --template collector/local/input.xlsx` |
| [任务拆分 / 合并](docs/capture-start.md) | `python -m analysis.collector_pack split --bank collector/local/bank.csv --out collector/local/tasks` · `python -m analysis.collector_pack merge --help` · `python -m analysis.collector_pack fetch-snapshots --run collector/local/run1 --dry-run` |
| [覆盖质控 / 双盲](docs/capture-qc.md) | `python -m analysis.capture_qc --help` · `python -m analysis.blind --help`（export → kappa → final） |
| [答辩导览](https://drkindhermit0618.github.io/GEO_audit_sandbox/#defense) / 本地证据包 | `python -m analysis.defense_pack --out collector/local/defense01 --minutes 5 --team 4`（示例耗时，请换成每平台每轮每题的实测值） |
| [审计六步演示](analysis/README.md) / [功效模拟](docs/formal-stats-memo.md) | `python -m analysis.pilot demo` · `make power-sim` |
| [草稿检查 / 域名复核](docs/draft-pipeline.md) | ★ `python -m sandbox.material_factory --check-only` · `python -m analysis.domain_review check`（先 export，人工核定后才可入库） |
| [离线基准 / 请求估算](sandbox/DEV_BENCHMARK.md) | `make benchmark-dryrun`（重写离线报告，保留原件时勿用） · `make benchmark-plan` |
| [Mock 演练](sandbox/DEV_BENCHMARK.md) | ★ `python -m sandbox.baseline_runner --mock --run-id rehearsal --repeats 3 --workers 4` |
| [授权后付费 / 盲评后评分](sandbox/DEV_BENCHMARK.md) | `make benchmark-live BENCH_ARGS="--run-id winter01"` · `make benchmark-score BENCH_ARGS="--run-id winter01 --max-cost 0.04"`（示例阈值不是付款限额） |
| [合成前沿 / 已评分 dev](docs/frontier.md) | ★ `python -m analysis.frontier --synthetic --out .venv/frontier-demo` · ★ `python -m analysis.frontier --run-id winter01 --budgets 0.01 0.04 --u 0.5 --delta 0.10 --seed 20261026 --out .venv/frontier-winter01` |

证据包默认读取 `pilot/domain_map.csv`（已核实项）与已有的 `sandbox/benchmarks/offline/report.json`，不会重跑实验。可追加 `--qc 质控目录 --frontier 前沿目录 --report 评测报告.json --stats 核定统计.json`。核定统计只需人工确认的汇总数，如 `{"approved_questions": 12, "reviewed_domains": 30}`（示例，域名数优先于表内统计）。缺项留空或标待补，不把已提问题数当作已核定题量。输出 `defense_summary.md` 和两组 SVG、300 DPI PNG；只在本地使用，导览页不加载这些文件。

[寒假批次参数](sandbox/DEV_BENCHMARK.md)中的 100 题扩展集须另行核定，不随仓库发布。原始回答、截图、评分映射、未核定草稿和密钥不入库。[CI 与 Pages 记录](https://github.com/Drkindhermit0618/GEO_audit_sandbox/actions/workflows/ci.yml)

## 项目团队

中南财经政法大学 · 2027 年大学生创新创业训练计划预立项 · 第十三届明理杯

**阚槿旭**（负责人） · **王飞林** · **管心怡** · **李奕铭**　｜　指导教师：**张子卿**

[研究设计](docs/formal-stats-memo.md) · [工程与复现](docs/README.md) · [团队分工](AGENTS.md) · [明理杯申报版本](https://github.com/Drkindhermit0618/GEO_audit_sandbox/tree/v0.1-minglibei-submission)

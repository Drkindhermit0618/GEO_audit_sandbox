# Generative Engine Optimization (GEO)：开源项目与研究定位

下表依据各行所链接的 GitHub 仓库说明核对研究对象和公开材料。四条脉络分别对应可见性、检索增强生成（RAG）防御、来源评级和回答判定。表中不比较跨数据集分数，也不把公开可读等同于许可复用。未运行第三方代码。

| 技术脉络 | 仓库与一手出处 | 研究对象或公开材料 | 与本研究的比较边界 |
|---|---|---|---|
| ① GEO 可见性 | [GEO Optimizer Audit / Auriti-Labs/geo-optimizer-skill](https://github.com/Auriti-Labs/geo-optimizer-skill) | 检查抓取可达性、结构化数据与内容，支持引用抽样 | 网站是否容易被发现，不表明所引页面是否可靠 |
| ① GEO 可见性 | [SamurAIGPT/geo-checker](https://github.com/SamurAIGPT/geo-checker) | 围绕落地页在 AI 搜索中的引用表现开展审计 | 同样观察引用，但本研究从问题出发保留无引用回答 |
| ① GEO 可见性 | [Wu-beining/generative-engine-optimization-research-hub](https://github.com/Wu-beining/generative-engine-optimization-research-hub) | 汇集可见性研究、基准与数据入口 | 用于发现文献，不将索引当作实验结果 |
| ② RAG 污染与防御 | [sleeepeer/PoisonedRAG](https://github.com/sleeepeer/PoisonedRAG) | 研究检索语料受污染时生成答案的变化 | 提供受控错误采纳问题的参照，不据此推断线上意图 |
| ② RAG 污染与防御 | [samkorn/rag-poisoning-architecture-bench](https://github.com/samkorn/rag-poisoning-architecture-bench) | 比较不同检索增强架构在语料污染下的表现 | 架构比较与固定题目下改变评级线索是不同干预 |
| ② RAG 污染与防御 | [CyberScienceLab/CEG-RAG](https://github.com/CyberScienceLab/CEG-RAG) | 利用重排器信号识别可疑上下文和片段，并在生成前替换片段 | 可对照何时触发复核；片段检测率不能替代答案正确率 |
| ② RAG 污染与防御 | [olliematthews/poisoned-rag-defense](https://github.com/olliematthews/poisoned-rag-defense) | 探索由独立模型在作答前检查上下文冲突与风险 | 额外检查应同时计入调用次数和串行轮次 |
| ③ 来源可靠性 | [osome-iu/ChatGPT_domain_rating](https://github.com/osome-iu/ChatGPT_domain_rating) | 以语言模型评估新闻媒体可信度，仓库说明对应较早版本 | 域名评分可作代理，不能直接充当页面真值 |
| ③ 来源可靠性 | [idiap/News-Media-Reliability](https://github.com/idiap/News-Media-Reliability) | 利用媒体来源之间的图关系估计可靠性 | 来源之间的关联不能回答单页是否适用于问题日期 |
| ③ 来源可靠性 | [ramybaly/News-Media-Reliability](https://github.com/ramybaly/News-Media-Reliability) | 提供媒体网站层面的事实性与偏向标签 | 可借鉴评级维度，不将媒体标签直接迁移至中文政务或医疗页面 |
| ④ 知识冲突与回答核验 | [zhaochen0110/conflictbank](https://github.com/zhaochen0110/conflictbank) | 评估知识冲突对语言模型回答的影响 | 冲突情境可用于区分回答采信哪一方，不能单凭引用判断采信 |
| ④ 知识冲突与回答核验 | [ParticleMedia/RAGTruth](https://github.com/ParticleMedia/RAGTruth) | 提供检索增强生成回答的幻觉标注语料 | 回答忠于证据与证据本身正确是两个判定；忠实复述也可能误采 |

## 三个交叉问题

1. **可见性 × 来源评级：高评级域名下的页面是否同样可信？** 四平台同题审计把域名代理评级与独立页面判定配对，分别报告全部引用和高评级引用中的错配，并给出 U 类上下界。无引用回答另计，避免把覆盖不足解释为低错配。
2. **来源评级 × 回答核验：错配何时伴随错误采纳？** 现实审计分开编码商业属性、可核验错误和回答立场。Winter100 则在本地用同题配对材料比较只看正文与额外获得评级的选页器。选错页不等于答错题；真实模型结果为 [TBD_REAL_RUN]。
3. **受控防御 × 运筹决策：何时值得加查？** 在调用、串行轮次和正确率约束下，比较静态分派与按信号复核，以 H、L 中较高的错采率为目标。3,900 点情景分析中，固定平均 4 次调用、3 轮、无缓存时，20% 是静态首次胜出的决策翻转率网格点，不是线上测得的临界值。

这三点是相对于表内项目的研究定位，不是对整个领域的首创声明。四平台审计、Winter100 选页和 Route B 情景求解使用不同证据，不能串成一条因果链。

本地依据：[方法](../en_paper_draft_v1/sec3_method_and_or.md) · [实验设置](../en_paper_draft_v1/sec4_experimental_setup.md) · [选页报告](../defense_benchmark_runner/baselines_report.md) · [敏感性分析](../or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md)

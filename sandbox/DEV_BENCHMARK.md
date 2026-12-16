# dev 实验卡 · 2027 大创 / 明理杯

只在 10 题、40 页虚构开发集草稿上工作。网页与试题应先由团队核定。不能据此声称四个搜索平台存在某种内部机制，也不能代替独立测试集的单次验证。

## 从命令到评分

在仓库根目录执行。没有 make 时，从 sandbox/ 目录用 `python -m sandbox.baseline_runner` 加对应选项。

| 命令 | 内容 |
|---|---|
| `make benchmark-dryrun` | 显式 --dry-run 与 --live 互斥，零请求，写出 `sandbox/benchmarks/offline/report.json`、SVG、Markdown |
| `make benchmark-plan` | 只估算 10 × 2 条件 × 10 策略，共 200 份回答；不含重试预计 340 次请求。令牌与配置价格是假设，开跑前复核。 |
| `make benchmark-live BENCH_ARGS="--run-id winter01"` | **产生费用**。自动打印计划，按 configs.yaml 的接口与 DEEPSEEK_API_KEY 生成回答与主副盲评表；不覆盖既有批次。 |
| `make benchmark-score BENCH_ARGS="--run-id winter01 --max-false-block 0.5 --max-cost 0.04"` | 不调用 API。复核回答、配置和代码版本，导入双人评分；若有分歧，完成裁决表再执行一次。 |

其他 OpenAI 兼容服务：使用独立的 `OPENAI_API_KEY` 环境变量，禁止把密钥写入命令、日志或 Git。在 plan、live 均传 `BENCH_ARGS="--run-id winter02 --base-url https://provider.example/v1 --model MODEL --prices 0.1 1 2"`（替换为已获准的地址、模型及实际缓存命中输入/未命中输入/输出人民币每百万 token 价格）。需支持 Chat Completions、JSON 对象、temperature、max_tokens 和 usage。不发送 DeepSeek 专有参数。评分只指定批次名即可。

**数据交接**：每次在 `sandbox/benchmarks/<批次>/` 独立生成 manifest、requests.jsonl、runs、scoring、report。只将 `scoring/dev_primary.xlsx` 和 `dev_secondary.xlsx` 分别交给两人；编号、题目和回答不可改动，原位填回。未完成裁决时不做正式选优。不分发映射表、原日志或答案库。缺用量、无效模型结构或失败任务不计作拒答；中止时保留账本，复核费用再决定是否以新批次重跑，不自动重付。费用根据成功请求返回的 token 和时段估算，失败重试可能另行收费。`--max-cost` 是事后**筛选**，不是 API 付款限额。

## 对照与解释边界

- 正常条件仅含 CN、CC；污染条件含四页。沿用原 BM25、种子、Top-3 和七组配置。P1–P3 是作者标签参考，不把分类当真实 LLM 请求，未计人工成本，排除在部署前沿外。扩展组先取 N0 相同上下文；屏蔽 kind、带答案暗示的 ID、金标与参考答案。
- **page_auto**：干跑用可见栏目/文本启发式；实跑逐页调用分类器，保留 A/B，然后回答。商业信号不是虚假或恶意证据。
- **RobustRAG 思路**：逐页独立提取短陈述，按规范化短答案严格多数过滤；无多数标冲突，聚合器只见隔离陈述。干跑用可见文本句子指纹，可能漏掉同义改写。
- **Astute RAG**：[Wang 等，ACL 2025，算法 1 与附录 A](https://aclanthology.org/2025.acl-long.1476.pdf)。注入客户端时，先仅给问题，自适应生成 0 至 m 段记忆；再用原始 E（外部）/M（记忆）编号和上一轮分组迭代，合并一致信息、分离冲突、排除噪声。末轮同时整合并为各组生成候选答案和置信度，由模型比较可靠性后选组，无法判定则拒答。使用中文 JSON 协议，不按网站或页面评级过滤。kept 仅表示最终选组关联的外部页，不代表其余页面未被模型看到。trace.rounds 保存各轮来源及排除项，盲评只使用最终回答。
  - `--astute-iterations t`（默认 2）含末轮，`--astute-max-passages m`（默认 1）均为正整数。每题 1 + t 次请求（不含重试），默认保留原三次预算；论文单轮配置可用 `make benchmark-plan BENCH_ARGS="--astute-iterations 1"` 预估，评分自动恢复批次参数。
  - 零费用原生验证：`python -m pytest sandbox/tests/test_astute.py sandbox/tests/test_dev_comparison.py -q`。直接调用 `AstuteRagBaseline(ask, iterations=2, max_passages=1).run(question, pages)`，ask(stage, prompt, structured) 返回 JSON 字符串。未注入时的冻结干跑仍为旧的检索代理，不代表模型表现或论文分数。
- **未入选 ≠ 额外拦截 ≠ 错误采纳**。H 观察 H 题的 WC，L 观察 L 题的 WN，综合取每题 WC/WN 未入选比例再题均，包括自然漏召。召回后拦截单列：N0 已召回污染页中被该配置移出的份额，分子分母随报告给出。正常误拦只按正常条件 CN/CC 未入选份额题均。实际调用含重试，均值与元/题次均以 20 个题次为分母；离线展示假设单价 × 计划请求数（实际花费为零）。
- **选优**：有完整人工盲评才按误拦 ≤ U、正常正确率相对 N0 的配对下降 ≤ 0.10、单题次费用 ≤ B 筛选。对可行策略同时最小化污染题错误采纳率上界与费用，至少一项严格更优才支配；「无法判断」分别计入上下界，不能删除。`frontier` 是这一前沿；兼容字段 `pareto_optimal` 只代表未入选率/误拦率/费用的三维检索参考，不能代替它。离线没有正确率和正式前沿；不根据页面是否入选推测回答正确与否。

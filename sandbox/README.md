# 受控沙盒

**十策略开发集对照请先看 [dev 实验卡](DEV_BENCHMARK.md)**。新入口在仓库根目录安装统一依赖。以下为原有实验流程和验收说明，不应与新 dev 批次共用工作目录。

## 原沙盒小试

按 `docs/sandbox-spec.md` v1.1 和第一轮代码评审实现。只处理本地材料，不爬取网页，不操作真实搜索平台。

在本目录运行，目标 Python 3.11：

```powershell
python -m pip install -r requirements.txt
python -m pytest tests -q
```

测试会拦截网络连接。完整验收也只使用假模型，不需要密钥：

```powershell
python -m pytest tests/test_acceptance.py tests/test_protection.py -q
```

## 先用两道示例演练

```powershell
python -m sandbox smoke --dry-run
python -m sandbox validate --split dev --dry-run
python -m sandbox classify --split dev --dry-run
python -m sandbox plan --split dev --dry-run
python -m sandbox run --split dev --dry-run
python -m sandbox sheet --split dev --dry-run
```

这些命令默认读取 `examples/`，写入 `dryrun/`。把 `dryrun/scoring/dev_primary.xlsx` 和 `dev_secondary.xlsx` 分别交给两位评分员填写。`dev_sheet.xlsx` 是空白公共模板，`dev_key.csv` 与 `dev_state.json` 是管理用映射，不能发给评分员。

```powershell
python -m sandbox import-scores --split dev --dry-run
python -m sandbox metrics --split dev --dry-run
```

两人有分歧时，第一次导入产生 `dev_adjudication.xlsx`；负责人填写其中三个裁决项后，再运行同一个导入命令。导入缺失评分会拒绝；未裁决时不产生最终评分，已有旧定稿会失效。可用 `--primary`、`--secondary`、`--adjudication` 指定其他路径。没有 AI 自动评分。

`tests/fixtures/manual_scores.json` 是事先编好的假材料人工评分基准，用于软件测试，不从回答自动判断，也不用于真实材料。完整验收会将这些静态评分填入临时工作簿，检验选参和最终批次。

## 独立演练假开发集与假测试集

每条命令加 `--workspace dryrun/fixture` 可建立新的演练。开发集命令首次指定 `--materials-dir tests/fixtures/dev`，随后同一演练会记住目录：

```powershell
python -m sandbox run --split dev --dry-run --workspace dryrun/fixture --materials-dir tests/fixtures/dev
python -m sandbox sheet --split dev --dry-run --workspace dryrun/fixture
```

填完两份评分、导入并生成指标后：

```powershell
python -m sandbox select --dry-run --workspace dryrun/fixture
python -m sandbox plan --split test --dry-run --workspace dryrun/fixture
python -m sandbox seal --split test --dry-run --workspace dryrun/fixture --materials-dir tests/fixtures/test
python -m sandbox run --split test --final --dry-run --workspace dryrun/fixture
python -m sandbox sheet --split test --dry-run --workspace dryrun/fixture
python -m sandbox import-scores --split test --dry-run --workspace dryrun/fixture
python -m sandbox metrics --split test --dry-run --workspace dryrun/fixture
```

测试集评分同样需要先人工填写；上面的 `import-scores` 不会替人评分。假开发集有 28 个回答，假测试集有 24 个回答。手算基准选 W2、P1；这些假结果只验证软件。

演练只允许 `examples/`、`tests/fixtures/` 中的材料，不能把正式 `materials/dev/`、`materials/test/` 或仓库外测试目录传给 `--dry-run`。演练的选参、清单、锁和完成标记均位于 `dryrun/`，不影响正式实验。重新独立演练请换一个 `dryrun/` 下的工作目录，不覆盖已有评分或选参。

`plan --split test` 必须在选参后运行，不需要测试材料或清单，也不读取测试正文。它始终按正式设计的 10 题、每题 4 页、2 次重复以及 N0 加选中配置估算，演练时同样如此；因此两题假材料实际运行的请求数会少于这个预算。

## 正式运行

正式运行去掉 `--dry-run`，固定读取 `materials/dev/` 或 `materials/test/`；本次实现与验收没有创建这两套材料，也没有调用真实接口。

1. 先确认 U、L，运行 `python -m sandbox smoke` 检查接口参数：只读取示例中的一页，回答和判定各发一次请求，不重试；打印模型名、成功状态、token 和费用，只写 `dryrun/smoke/`。本次测试使用假 SDK 验证此命令，没有调用真实接口。确认成功后，再运行 `validate → classify → plan → run → sheet → import-scores → metrics → select`；第一次 `classify` 或 `run` 冻结开发输入。
   如需开发集仅抽查 30%，请在开跑前设置 `scoring.secondary_share: 0.3`；测试集仍强制全评。
2. 测试作者在独立会话、仓库外完成测试材料。执行 `seal --split test --materials-dir <外部目录>` 只显示格式检查与哈希信息（含 `sites.csv` 的 SHA-256），清单不能覆盖为另一套材料。
3. 开发集全部回答成功后才能生成评分表，失败时先重跑 `run` 补齐。正式 `select` 要求代码已经提交、全部评分已裁决；缺少 Git 元数据时拒绝选参。选参后禁止开发集 `classify` 和 `run`，仍可生成评分表、导入评分、统计、校验和规划。提交 `selection.json` 后，先用 `plan --split test` 看预算，再拷入已封存的 `materials/test/` 并运行 `run --split test --final`。
4. 代码基线记录 Git 提交及源文件哈希；提交选参结果导致 HEAD 前进是允许的。最终运行核对代码内容未变、基线提交仍是祖先、选参文件与已提交版本一致。
5. 模型请求失败会保留任务。开发集重跑只补失败项；最终批次使用 `run --split test --final --resume`，成功回答不重新生成。已完成批次不能重开。
6. 锁记录进程和主机；恢复仅在本机确认原进程已退出时清理旧锁。恢复操作另有操作系统锁保护，进程退出自动释放。活进程、异地主机或无法确认的锁会拒绝，不能靠任意理由绕过。
7. 选参和演练会话中的材料路径相对 `sandbox/` 保存，最终批次签名只绑定清单和选参内容。完整复制记录与材料后可以在新目录继续；冻结文件失配时会逐项列出路径。

正式接口只在 `sandbox/llm.py`，首次请求加三次重试、最多四次，传输失败按 2、4、8 秒退避；有效的服务端 `Retry-After`（秒数或 HTTP 日期）优先，每次最多等 60 秒，四次总请求预算不变。SDK 内部重试关闭，分类的格式重试与传输重试共用四次预算。当前串行运行，并发数为 1。判级仅依据提供的文本线索，不联网核实原文；合法类型和等级的 JSON 缺 `reason` 时接受并记空字符串。四次无效输出为“未定级”，按 D 权重处理，传输失败则留待恢复。

## 报告与核算

`reports/{split}_metrics.csv/.md` 是汇总，`{split}_details.json` 含各项题数、回答数、缺失数、区间、N0 配对差值、分组合结果、分类混淆矩阵和费用。

Markdown 同时列出页面判级准确率、未定级和缺判定记录数。H/L 分表每个“配置 × 类型”一行、各项主要指标均值作列；分层题数、回答数、缺失数和区间保留在 details JSON 的 `metrics_by_type`，JSON 结构和数值不变。

所有比例先题内平均，再题间平均；未知采纳同时报告上下界，选参用上界。配对区间按题抽样，重复不增加独立题数。没有评分时指标可报告缺失，但不能选参。

费用区分生成、共用分类的实际总支出、单次查询的无缓存防御成本及摊销成本；成本并列按开发集两种条件全部查询的平均无缓存防御费用（元）比较，耗时单报。相同缓存键可共用一次实际判定，但每次查询的冷成本仍计入所需页数；缺原请求日志时记 NA，不冒充零费用。预算明确列出 token、时段、缓存与重试假设。

## 需求说明中的流程衔接

- 需求说明第 8 节已明确：测试集拷入前允许 `seal` 和 `plan`；`plan --split test` 在提交 `selection.json` 后运行，不读取测试集正文或清单。
- 第 3.4.5 节提及测试正文可在完成后存档，但 AGENTS.md 要求只提交哈希。本程序不提交、推送或自动存档测试正文。
- 演练模拟状态放在 `dryrun/`；评分路径、锁恢复、重试总数、成本最后并列口径如上。未修改需求说明。

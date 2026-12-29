# Winter100 大模型防御实跑与五策略运筹桥接

Python 3.11+，仅标准库。仓库根目录打开 PowerShell。以下第一组只跑本地 Mock：

```powershell
cd research_deliverables\llm_defense_executor
py -3 -B test_llm_executor_mock.py
```

## 人工授权后在沙箱外运行

先在当前进程安全注入 API_KEY，不把密钥写进脚本或命令历史。API_BASE 是到版本号为止的兼容接口根地址，程序追加 /chat/completions。设置 MODEL 为该端点可用的能在指定输出上限内返回 JSON 的模型。远端只接受 HTTPS；本机可用 http://127.0.0.1:11434/v1 和非空占位密钥。使用前确认允许发送题干、正文和 L1 评级。

将下列占位符换成已核实的值，价格为人民币/百万 token，最多三位小数。INPUT_CAP 是供应方保证的单请求计费输入上界（不确定时使用整个上下文上限），不是自动截断。以下在上面的目录执行：

```powershell
$env:API_BASE = '<兼容接口根地址>'
$env:MODEL = '<模型名>'
$common = @('--live','--run','winter','--input-cap','<INPUT_CAP>','--input-per-million','<输入最高价>','--output-per-million','<输出最高价>','--timeout','90','--retries','2')
py -3 -B run_llm_benchmark.py @common --limit 2 --max-cost-rmb 1
```

确认样本后，从同一账本续跑到 400 行并自动求解（示例累计上限 20 元，仅经授权后使用）：

```powershell
py -3 -B run_llm_benchmark.py @common --limit 400 --max-cost-rmb 20; if ($LASTEXITCODE -eq 0) { py -3 -B export_to_or_inputs.py --run winter --B 4 --L 3 --ac 0.87 --ar 0.54 }
```

- DeepSeek-V4.1-Flash：默认不发送 `thinking`，沿用服务端模式。需要关闭思考时，在原命令末尾追加 `--disable-thinking`，请求体增加 `"thinking": {"type": "disabled"}`。不支持此字段的接口请省略该参数。
- `--json-object` 在请求体顶层增加 `"response_format": {"type": "json_object"}`，默认不发送。可与其他选项合用，例如 `--disable-thinking --json-object --max-output-tokens 2048`。
- `--max-output-tokens` 指定每次请求的 `max_tokens`（正整数，默认 512），同时用于预算预留和返回用量上界检查。三个选项可独立使用，例如保留默认思考模式时只追加 `--max-output-tokens 2048`。
- 每次发送（含重试）前将 INPUT_CAP × 输入价 + MAX_OUTPUT_TOKENS × 输出价除以百万，以整数纳元预留，超预算不发送，退出 2。返回 usage 后按实际数量结算；超时、缺 usage 或中断保留满额，超出声明上界则停机核账。仅本地免费服务可填双零。硬限针对本账本和声明的计费合同；价格填低、额外收费或供应方不遵守上界无法由客户端兜底，应另设服务端配额。
- run_winter/events.jsonl 每步落盘。重跑原命令复用成功步骤；只允许扩大或保持行数，预算是整个 run 累计值。更改思考模式、JSON 模式、输出上限、模型、价格、代码或端点须换 --run，预算不跨目录。超时、连接错误、408/429/5xx 指数退避。异常 JSON 不猜答案，停止后可续跑。断电后先确认无活跃进程、核账，再处理残留 writer.lock；破损尾行拒绝继续，勿删除账本重置费用。未确认请求可能重复收费。
- summary.csv / summary.json 在完成或熔断时更新。按已完成行算平均调用和串行轮次，所有步骤串行，重试也计一轮；attempts 和费用含未完成行。调用数按发送前持久化的尝试计，崩溃窗口可能高估，不能证明服务端收到。Token 列仅含有 usage 的请求，unknown_usage 单列。运行目录不提交。

## 评测与求解口径

沿用 defense_benchmark_runner 的 Top-1 页选择，不是自由回答语义正确率。只发送 blind 的题干与正文；L1 额外从同版 debiased 文件按种子 20261229 还原 A–D，逐页核对顺序，不从答案键取评级。推理结束后本地读取 key，逐行校验标签、领域映射。L0 直接选页，L1 提示信源分级，L2 单轮内容核查，L3 初筛触发时再核查，L4 四页分别核验后汇总裁决。高信源伪装单列 poison_high_tier_disguised 正确率，错采率为其补数。

accuracy 覆盖全部四情景；clean 为正常题，risk 为低级商业与高信源伪装两情景合并，最坏领域错采率为这两情景各领域选错比例的最大值。消融仅进入总体及分项。完整数据各题等权；小样本只作联调，缺组留空，禁止导出。无显著性或平台内部机制推断。

原 or_defense_v2_three_constraints/solve_three_constraints_or.py 的 read() 只读旧表，solve() 固定 PKWT 四列及情景成本，不能原生加载五策略 JSON。此处 export_to_or_inputs.py 写出并回读 run_winter/or_inputs.json，调用原模块 intersection/dot，五策略按概率混合，约束平均调用 ≤ B、串行轮次 ≤ L、正常/风险正确率 ≥ ac/ar，最小化各领域混合错采率最大值，同分选低调用。L3 用观测值，不再推算触发概率。无可行方案输出 feasible=false。仅替代静态混合求解，不覆盖原脚本或其动态情景分析。

# Winter100 预算与极端故障模拟器验收

在 exp/winter100-dev 上，仅新增 sandbox/prereg_winter_test_v1/budget_sim_kit/，完成离线预算推演、真实本地门控压测与回滚演练。

**结论：** 默认 100 题、外模 10 倍、无空筛无重试，计划 19,200 次，按模板正常用量估算 ¥104.9664，预占上界 ¥971.52，距千元仅 ¥28.48。按整百分点扫描，3% 附加重试即不能保证封顶安全；这不意味着实际一定熔断。60/50 题仅为成本备选，不符合正式四领域各 25 题的题本校验。极端满重试时三案均不能保证安全。

## 验收证据

- Codex / OpenAI，本机 Python 3.12.14 标准库。19/19 包测试、verify_p1.py 33/33、门控 30/30，均无失败、无跳过。入口均以 sys.addaudithook 拒绝 socket.*；观察到 0 个事件、API 0 次、实付 ¥0.00。未读取独立测试集，未提交或推送。
- 上游回归用 runpy 原样执行，唯一临时目录重定向是把 tempfile.TemporaryDirectory 的 dir 固定在本包，不改测试源码。演练与临时 SQLite 均已清理。
- Windows 创建链接返回 WinError 1314，改用受控 Path.is_symlink 模拟拒绝；没有宣称真实链接创建成功。独立副本 dry-run 前后完全相同，实清后四份源文件 SHA-256 与原件逐一相等；另一次实清保留人工编辑的 Markdown。
- 首轮检查发现父目录无 config_template.json；实际模板位于 model_adapter_kit/config_template.json。初跑两次夹具错误（双模型空列表、局部回调尚未绑定）已修正并复跑；日志保留原始异常。缺价用例的“禁止真实请求”为预期 stderr。
- 用 suite_health_kit/run_full_suite_check.py 的 protected() 核对协议及 materials/dev、dev_winter、dev_winter_v2、dryrun、runs。父目录用 inventory() 仅取文件并排除新包。对相对路径→SHA-256 映射按 json.dumps(sort_keys=True) 编码后取 SHA-256，逐键比对，不只比数量。

|范围|写前 SHA-256|写后 SHA-256|新增/删除/变化|
|---|---|---|---|
|保护清单 620|ac3999b2bcf95dc0eda6eda4cd54091dba0cc87f2f1c1059f75744167510c353|ac3999b2bcf95dc0eda6eda4cd54091dba0cc87f2f1c1059f75744167510c353|0/0/0|
|父目录 102|567cd3f1180a214cf16dcee2b1492924db12b9498a6eb5a407fcad4e6e1dedd4|567cd3f1180a214cf16dcee2b1492924db12b9498a6eb5a407fcad4e6e1dedd4|0/0/0|

## 在包目录执行

```powershell
python -B -X utf8 budget_sim_cli.py simulate --questions 100,60,50 --empty 0.25 --profile normal,long,full --retry 0,0.10,0.25,0.35 --multiplier 1,5,10 --cap 1000 --fuse 1000 --max-tokens 512 --concurrency 4 --latency 1 --out matrix
python -B -X utf8 budget_sim_cli.py stress-gate --out gates
python -B -X utf8 budget_sim_cli.py compare-plans --retry 0.10 --multiplier 10 --out plans
python -B -X utf8 rollback.py --out matrix --dry-run
python -B -X utf8 rollback.py --out matrix
python -B -X utf8 test_budget_sim.py
```

输出目录相对包根，父级须已存在。每目录含子命令同名 JSON、Markdown 和 budget-sim-manifest.json。默认拒绝已有目录（退出 2）；--force 仅同命令、清单及两份摘要匹配时重写。不跟随链接，不接受 ..。回滚按清单校验，不删除未登记或已改动的报告。JSON 金额用十进制字符串。

## 真实契约与计算假设

1. winter_cli.run 转交 runner_skeleton；validate_test_set 默认 max_tokens=512、倍率 10、cap=fuse=1000。每模型 normal/H/L × body/rewrite × 16 节点（grade 四票、W2/W2_C、memory/P、T 与 K 各三票加聚合）。仅两种 W 可空筛，每模型扣 floor(12n×空筛比)。schema 预检不扣空筛：0 < 96n×0.0092×(1+m) ≤ fuse ≤ cap。上游允许整数 1–100，本包情景限定 1–10。历史估算为 96n×2.84014572/3188 乘 2 和 11，四位小数；仅将上游浮点返回作比对，模拟自身全用 Decimal。
2. 模板主模输入/输出每百万 1/2 元，外模按 m 倍。normal、long、full 分别采用（输入，普通输出，判级输出）=（800，128，4）、（2400，384，32）、（3000，max_tokens，64）；普通输出截至参数上限，判级独立上限 64。按 3000×输入价 + max(64,max_tokens)×输出价 ≤ 9200×对应倍率验价。超价时禁止据封顶值放行。
3. 重试比为每有效请求额外尝试次数，非失败概率；按模型内判级和其他两类分别向上取整。模板最多重试 3 次。含重试次数是未提前停止的需求量；费用估算假定每次都按该档计费，时间按 ceil(次数/并发)×延迟，不含退避和排队。单题均价与新增第 n 题的差分边际成本分列。
4. runner 允许预占等线，adapter 在 spent+held+unit ≥ min(cap,fuse) 时阻断。顺序峰值按成功项实结、重试留扣、最后一笔外模普通节点结算前计算；封顶按全部尝试耗尽各自预占。预算余量=cap−封顶。降级或修参取封顶风险、预检失败或单价不合格任一；阈值固定其余条件，扫描 0–300 整数百分比及 1–10 整数倍率，— 为范围内未触发或不适用。
5. runner 使用合成行、内存库、替身请求，不进入真实授权；adapter 用模板、模拟传输、单写者在途重入与 429 重试。断电用预扣提交后抛出 BaseException 再关闭重开模拟，不是物理断电或并行吞吐测试。

## 默认方案与极端上界（末三行）

|题量|分布|重试比|外模倍率|计划|空筛|含重试|估算元|封顶元|预算余量元|单题元|秒|顺序预估熔断|封顶熔断风险|需降级或修参|边际元|首次降级重试%|首次降级倍率|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|100|normal|0|10|19200|0|19200|104.9664|971.5200|28.4800|1.049664|19200|False|False|False|1.049664|3|—|
|60|normal|0|10|11520|0|11520|62.97984|582.9120|417.0880|1.049664|11520|False|False|False|1.049664|72|—|
|50|normal|0|10|9600|0|9600|52.4832|485.7600|514.2400|1.049664|9600|False|False|False|1.049664|106|—|
|100|full|3|10|19200|0|76800|1605.12|3886.0800|-2886.0800|16.0512|76800|True|True|True|16.0512|3|2|
|60|full|3|10|11520|0|46080|963.072|2331.6480|-1331.6480|16.0512|46080|True|True|True|16.0512|72|4|
|50|full|3|10|9600|0|38400|802.56|1943.0400|-943.0400|16.0512|38400|True|True|True|16.0512|106|5|

## 真实门控逐项结果

|检查|预期|实测|通过|
|---|---|---|---|
|schema 等线|True|True|True|
|schema 低于预占|False|False|True|
|runner 单价恰好通过至授权门|未授权|未授权|True|
|runner 单价超限|计划单价超预留|计划单价超预留|True|
|runner 极端输出|计划单价超预留|计划单价超预留|True|
|runner 负价|地址或价格错误|地址或价格错误|True|
|runner 缺价|双模型配置不全，零请求|双模型配置不全，零请求|True|
|runner 累计等线放行|192|192|True|
|runner 预检不足|预算超限|预算超限|True|
|runner 超额待对账|单次费用超预留，保留 pending 对账|单次费用超预留，保留 pending 对账|True|
|adapter 单价 -1|invalid price|invalid price|True|
|adapter 单价 0|invalid price|invalid price|True|
|adapter 单价 NaN|invalid price|invalid price|True|
|adapter 单价 abc|invalid price|invalid price|True|
|adapter 单价 Infinity|invalid price|invalid price|True|
|adapter 单价 None|forbidden configuration|forbidden configuration|True|
|adapter 单价 4|price exceeds reserve|price exceeds reserve|True|
|adapter 恰好触线|fused|fused|True|
|adapter 单笔预占超限|fused|fused|True|
|adapter 首笔|0.001|0.001|True|
|重复键不重扣|0.001|0.001|True|
|同键异文|key conflict|key conflict|True|
|累计超限|fused|fused|True|
|实际单次超限|overrun; reconcile|overrun; reconcile|True|
|超支入账停机|0.009201/True|0.009201/True|True|
|在途并发请求|pending reconciliation|pending reconciliation|True|
|429 二次预扣叠加|fused|fused|True|
|保留首次预扣|0.0092|0.0092|True|
|重开已付及在途|0.001/0.0092|0.001/0.0092|True|
|重启拒绝续扣|pending reconciliation|pending reconciliation|True|

## 交付指纹

相对本包根。报告自身的完整字节数与 SHA-256 见 budget_sim_verification.log 末尾；日志自身以封口前缀摘要和最终全量回读校验，避免自引用。

|文件|字节|SHA-256|
|---|---:|---|
|budget_sim_cli.py|10411|f49d90197a10435211373f230e68c3ee99b2d8a487ae5343025e2e7800485795|
|gates.py|6327|319952c6d4094e59fa34bd06cf6c083291489278e27bef445b2ecbc185c307d7|
|rollback.py|1165|9effac582d1881f4d0e9f5de872d2e6490da1804cc5cffc65cda7c988c11a1dc|
|test_budget_sim.py|7498|d6834032b21ca26ba386f0399264ca23625666d16c9b77951070a056b95c9318|

验收记录结束。

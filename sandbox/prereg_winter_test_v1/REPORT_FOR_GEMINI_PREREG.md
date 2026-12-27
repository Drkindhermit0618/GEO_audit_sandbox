# 寒假预注册 v1｜交接与离线验收
分支 exp/winter100-dev。目标目录 sandbox/prereg_winter_test_v1/ 已有六个未跟踪文件，本轮复用合成样例和体检入口，补强协议、结构校验、执行器并更新交接报告、新建日志。仅空壳自测通过，不代表独立审查、真实接口验收或正式结果。0 次请求，¥0.00。未接触独立题本。

## 清单（相对本目录）
|文件|字节|SHA-256|
|---|---:|---|
|mock_fixture.json|3467|5c8480532866f6d4e0c20fa83b5405f77ead63d449034514fafe88aaa1a885d4|
|PREREGISTRATION_PROTOCOL.md|8086|1d154c598d5f38a914e3b8b537e0fe15eb319c86b36dd6c7282d0ad300045d39|
|runner_skeleton.py|6686|830c15f173aa2be1858d490d89df0b6968b9026239ff3525e49649c07d044d9a|
|schema.py|5021|2a9e2252139751ef00c58f29da0d366a09d45c634a474c87f3215268d9c0a028|
|validate_test_set.py|1129|2c9e7125ed3bcca6ba317ad6ad6445d08fd7bd2198d6cb02f11a901296057aa8|
另含 REPORT_FOR_GEMINI_PREREG.md（本报告，最终摘要见 verification.log）、verification.log（命令、回读、差异和原稿；自哈希在终端回读，避免循环）。可用 PowerShell：Get-FileHash ./* -Algorithm SHA256。

## 自审
|实测事实|初步推断与竞争解释|最小补证动作|
|---|---|---|
|两题体检通过；内存 SQLite 384 个模拟节点，usage 0|只验证调度，不证明外部接口可用|另行授权后核对兼容性、usage、硬限额|
|未加 mock 开关退出 2；合成碰撞、镜像破坏、缺页、坏链接、11 倍超预算均拦截|字面过滤不排除语义复用或虚假 B 页|双人比对来源、事实和快照|
|前后 git status -uno 无输出；定向未跟踪项限本目录|不能仅凭 Git 证明忽略文件不变|日志复核四项开发依据哈希|
|路线 B 已有 3188 次，非本轮调用|80 题预测 15360 次，约 ¥13.68–75.26；默认预占 ¥777.216 高于实时线 ¥750|最坏情形会提前停止；不提高熔断线、不发布残缺确认结果|

## 寒假启动（进入本目录，Python 3.12，以下为未来命令）
1. 保管员按协议完成盲审及签封，私有隔离副本运行；不得提交题本、数据库、密钥或响应。复核团标与页级映射，确定不同厂商、同一价格口径和供应商硬限额。统计导出仅预留签名，正式开考前另行实现、独审并冻结；本轮未放行付费。
2. 将 INPUT 替换为获批候选文件路径。体检 JSON 在 stdout，Markdown 在 stderr。自测才用 mock_fixture.json 加 --allow-mock。
   - python -B validate_test_set.py INPUT
   - python -B runner_skeleton.py INPUT --dry-run
3. 由保管员注入 MAIN_MODEL_ 与 EXT_MODEL_ 两组环境变量，每组后缀 BASE_URL、API_KEY、NAME、INPUT_CNY_M、OUTPUT_CNY_M（元/百万 token），主名 deepseek-flash。核实每笔输入上界、定价与预占；模型、题本、价格及脚本冻结后负责人授权 WINTER_AUTH=FROZEN。
   - python -B runner_skeleton.py INPUT --live
4. 同目录同指纹重启复用 winter.sqlite；pending 先人工核账，不清库重跑。按题盲评，执行协议第 4 节并填写三栏表。未配置不得开考。

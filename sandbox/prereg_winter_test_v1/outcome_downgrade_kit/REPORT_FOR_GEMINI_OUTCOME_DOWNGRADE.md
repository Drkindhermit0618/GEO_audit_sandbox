# 寒假实测结果分叉与论文论点降档｜离线验收

SYNTHETIC_REHEARSAL / OUTCOME_DOWNGRADE_SANDBOX

寒假开跑前的预注册合成推演，不是已观测到的真实实验结果。A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。待检验论点：信源分级宜作底线安检门，不宜作高分加权器。

## 裁决速览

|情景|模拟 arXiv 裁决|给张子卿老师的建议|
|---|---|---|
|S1 三柱全强|GO|张子卿老师，按这组合成条件，可按三柱写作。|
|S2 强错配与边际防御|DOWNGRADE_GO|张子卿老师，按这组合成条件，收窄论点，测量与失效边界论文：保留错配测量与负结果，报告边际收益。|
|S3 判分捷径减弱|DOWNGRADE_GO|张子卿老师，按这组合成条件，收窄论点，仅报告弱失真。|
|S4 双盲未达标|HOLD|张子卿老师，按这组合成条件，先暂停确认性解读，重做270条分层双盲标注并复核一致性。|
|S5 U 类翻转与平台缺口|DOWNGRADE_GO|张子卿老师，按这组合成条件，收窄论点，第五课 B 路线：仅报可得的3个平台，并列报告 U 类最优与最差界，仅描述3个平台的错配分布及上下界。|

## 判定与复现

- 输入：downgrade_engine.decide(**BASE)，以具名参数替换合成值。n 为分层双盲条数，real_holdout 仅是假设。worst、best 为错配方向对比量的两界，夹住或触及 threshold 即收窄；不按 U 占比单独定性。status 为三级状态，detail 保留 QUALIFIED_BOUND_SENSITIVE。
- 270 条、κ 和 α 双达 0.80 且假设完成真实留出才可进入放行判断。HOLD 优先。GO 不代表实际投稿许可。
- CPython 3.12.14，在本包 PowerShell 先设 $env:PYTHONHASHSEED='0'，以 python -B -X utf8 依次运行 acceptance.py、cli.py verify。首次 cli.py build；已有完整产物用 cli.py build --force 幂等校验。rollback.py --dry-run 预检，rollback.py 仅删完整五件套，之后重新 build。
- 清单自哈希为删除 self_sha256 后按 cli.encode 序列化的 SHA-256。校验以当前引擎重新生成的字节为准。
- 单测 57/57，父级隔离副本 33/33，均零跳过。保护 620、父目录 430 文件，开发前→验收前、验收前→验收后、开发前→验收后删除/新增/变化均 [0,0,0]。
- 隔离副本逐件追加和缺件共 40 次拒绝，退出 2 且现场不变。重复构建 2，合法强制与验证 0。预演无删除，真回滚保留 note.txt 和 other.bin，重建 5/5 字节与哈希相同。
- 首次隔离回归缺 cases.jsonl，已补复制并校验。沙箱 os.link 曾报 WinError 5，已保留原始日志；下列链接结果来自重跑。hardlink REAL；symlink WinError 1314 SIMULATED。模拟仅表示 lstat 分支测试，不等同真实链接。
- socket_events=0，api_calls=0，¥0.00；零 pyc，随机临时目录已清理。命令、输出及文件摘要见 outcome_downgrade_verification.log。

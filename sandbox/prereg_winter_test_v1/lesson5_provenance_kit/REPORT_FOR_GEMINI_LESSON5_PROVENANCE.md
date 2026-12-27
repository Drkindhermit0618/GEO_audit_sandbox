# 第五课 B 路线｜五级数据来源核查账本与防泄漏离线审计器

PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL

第 22 套离线工程包。分支 exp/winter100-dev，HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef。仅新增 sandbox/prereg_winter_test_v1/lesson5_provenance_kit/。本次为实现及离线自验，不代替独立审查或负责人放行。

## 口径与证据

四平台（豆包、DeepSeek、腾讯元宝、千问）合计 2,160 个计划引用位，不是已采集样本。另列本地受控抗投毒和去捷径自动判分，各来源均停留在 only_described。未授权、未读样例、未得出平台排名或防御效果。A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。商业内容、虚假内容与恶意投毒不等同，引用不代表采纳。U 类须另报敏感性上下界，不直接赋级。

- provenance_auditor.advance 只允许相邻晋级；audit_source 对状态逐层核验描述、入口、许可、样例、字段和覆盖证明引用。注册、申请不是授权。核查的是结构化声明，证据真伪及个体连接键语义仍需人工复核。汇总数据或无个体键不得推断个体关联。
- audit_rows 接收 query_id、source_domain、split、independent 及分母定义和计数。按题聚类，域名去尾点并忽略大小写；调用侧需预先统一域名粒度。train/calibration/holdout 仅作合成分区标签。看板中的四个告警为刻意构造的反例，不是实际泄漏。
- 每项来源的分析单位、字段单位、连接键、许可边界、反例、分母与 downgrade_plan 见 example/out/provenance_summary.json 及账本。HTML 无脚本、无外部资源，CSP 默认全部拒绝；TeX 为中文文档插入片段，未做排版编译。

## 验收结果

|检查|结果|
|---|---|
|CPython 3.12.14 标准库，本包 / 随机临时副本 verify_p1.py|55/55、33/33，零跳过|
|开发前→验收前、验收前→验收后、开发前→验收后|保护 620、既有父目录 392，各次 [删除, 新增, 变化] 均为 [0, 0, 0]|
|重复构建 / 合法强制重建|退出 2 / 0|
|逐件追加篡改 5/5|verify、强制重建、回滚、预演均退出 2，拒绝后文件不变|
|预演 / 真回滚 / 再构建|预演无修改，真回滚仅移除五件；重建 5/5 字节和 SHA-256 相同；临时夹具 note.txt、other.bin 原样保留|
|链接|真实硬链接拒绝；Windows 创建符号链接报 WinError 1314，以 lstat 返回符号链接类型模拟拒绝，未实测真实符号链接|
|网络与费用|socket_events=0，api_calls=0，¥0.00；无模型调用、无缓存或临时目录残留|

首次沙箱内硬链接创建被 WinError 5 拒绝，55 项中 1 项报错，退出 1；保留原始日志。获准在沙箱外以同一脚本离线重跑，真实硬链接创建和拦截通过，退出 0。未修改父级脚本；在包内随机目录复制经哈希校验的父级脚本与必要开发夹具，避免从父目录发现并行包。快照在递归前排除 lesson5_provenance_kit、lesson5_figure_spec_kit、lesson5_briefing_kit。620 项为 dryrun、runs、三套 dev 材料及父级协议，与父目录集合有交集。未读取正式留出集。

## 复现与回滚

在本包目录、具备真实硬链接权限的 PowerShell 中，使用 CPython 3.12，不加 -O：

```powershell
$env:PYTHONHASHSEED='0'
python -B -X utf8 acceptance.py
python -B -X utf8 cli.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
python -B -X utf8 cli.py build --force
```

验收脚本绑定本次基线，追加日志并重建示例。回滚限定在 example/out 的五个固定名称，不删除其他文件。若缺件或内容改变先人工核对，不能用 --force 覆盖。清单自哈希以移除 self_sha256 后的排序 JSON（UTF-8，缩进 2，保留中文，末尾 LF）计算；清单文件本身的完整哈希见下表。

## 回读清单（相对本包）

|文件|字节|SHA-256|
|---|---:|---|
|acceptance.py|5099|31ae4a346d9e134e019d35ef29b39bd700c529f06d6c1e48bed3ad11584c6a61|
|baseline.json|127063|a06f6e7bc5d3fa51a5054319394707162d4db2255e03986f52940e53ad65e1d8|
|cli.py|5933|5de7b93f8a7f0d77eab66a1f3adf7cb1d39a76e3ff32d442f4cb106ddd6f1cfb|
|example/out/provenance_ledger.md|5037|d070c06dc18619467381e1a7042d347b2f507ccea085d1b43d388ad6f58e81d7|
|example/out/provenance_ledger.tex|5279|5bba4df3da9f17f09984899d8e3809d2fd3dccb6d9f1507d425420bb636827a6|
|example/out/provenance_manifest.json|732|389bb29c15bc4c7455d6b4e9c73ba058b483d3b0118aacbef6f1e38522aedbd1|
|example/out/provenance_report.html|7072|85328ec0290ee26d851cd14df143de8aca4e94037413cdceae81434ee5406711|
|example/out/provenance_summary.json|7582|2cb3e97123546f8b48f387c2200ea9a2143df694c84802168cd7e979be82ec47|
|provenance_auditor.py|7054|ca7a0d7122d0415ba14584392d96340bb53bd2ef432cc9a5e0e997b2bbfb7ca7|
|rollback.py|140|239673d9b486ea8a6cb76e7198325400758e9d99e7e36ae152323ca42dcd3f35|
|snapshot.py|1244|1d53bf5d7eaf157429ad0f27582a52c591a1c76eff7689b3e326de73f7075644|
|test_provenance_audit.py|8174|d6e4563ce9e7bc2a0e686cb2a54b7118ee811b7397848353d36ed281ab899b6f|

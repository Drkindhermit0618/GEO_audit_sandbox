# 四平台引用域名—内容错配诊断器验收报告 · SYNTHETIC

分支 exp/winter100-dev。本次为本机标准库离线自测，不是正式平台结论或独立放行。270 条合成记录覆盖四平台各自的全部 20 个评级组合。未调用模型或采集平台，未读独立测试集。

## 实测结果

- 工具包 44/44，父目录 33/33，无跳过。parent_check.py 通过 runpy 执行原 verify_p1.py，同时重定向 tempfile.tempdir 和 TemporaryDirectory（包括显式 dir）。隔离目录均已清理。
- Windows 实测创建符号链接返回 WinError 1314；改用 Path.is_symlink 受控模拟，未实测真实链接。目录、普通文件重解析点均用 FILE_ATTRIBUTE_REPARSE_POINT 和对应 st_mode（S_IFDIR、S_IFREG）模拟。
- 首轮清单损坏测试误期望 KeyError；非规范 JSON 先被 ValueError 拒绝。修正测试预期后全量重跑，首轮错误保留在日志中。
- 620 个保护文件、288 个父目录既有文件逐文件 SHA-256 前后对照，新增/删除/变更均为 [0, 0, 0]。仅新增本包，未提交或推送。
- sys.addaudithook 拒绝 socket.*；socket_events=0，api_calls=0，费用 ¥0.00。审计钩子同步计数并阻断 urllib.Request、http.client.connect 与 http.client.send 请求尝试。
- analyze、build、verify 成功；重复构建退出 2；预演未改字节；回滚清空五件，原地重建 SHA-256 逐个一致 5/5，复验通过。另测合法强制覆盖成功，篡改后验证与强制覆盖均退出 2。真实回滚保留手改表、外加二进制与文本，逐字节相同。

## 全量引用级指标

|指标|事件/有效|比例|U 全量界限|
|---|---:|---:|---:|
|形式引用未采纳|33/198|16.67%|12.22%–38.89%|
|幽灵引用|96/234|41.03%|35.56%–48.89%|
|高挂低质|73/228|32.02%|27.04%–35.19%|
|低挂高质|67/228|29.39%|24.81%–32.22%|
|总体评级错配|184/228|80.70%|68.15%–83.70%|

前三项剔除内容 U 后以全部已判级引用为分母；上下界以全部引用为分母，仅将站点评级允许的未知计入最坏情形。幽灵看存在性，形式未采纳看存在且未采纳；已确定不满足者保留，无法判定者进入敏感性分析。域名榜占比以该域全部引用为分母。各情形附 Wilson 95% 区间，空分母为 null。双侧 Fisher 按固定边际整数概率求和，每指标单独校正六对，α=0.05。无有效分母时不检验，校正保留该槽位。引用不代表采纳，评级差异不证明投毒或防御失效。没有题号，不能替代正式按题聚类推断。

## 复现与边界

在本包目录执行（Python 3.12，-B 禁写字节码）：

    python -B -X utf8 acceptance.py
    python -B -X utf8 domain_mismatch.py analyze -i example/citations.csv
    python -B -X utf8 domain_mismatch.py build -i example/citations.csv -o example/out --force
    python -B -X utf8 domain_mismatch.py verify -i example/citations.csv -o example/out
    python -B -X utf8 rollback.py -o example/out --dry-run

去掉 --dry-run 才执行删除。缺 dataset_mode 须显式 --mode SYNTHETIC 或 REAL，不能混合。输入支持 UTF-8 CSV/JSONL。主域采用 IDNA、小写和内置复合后缀表，其他按末两段，不是完整公共后缀库；罕见后缀须预核。输出不含原 URL 或引用 ID。TeX 需中文支持与 booktabs。

清单不能直接存自身最终字节的普通哈希；自项对固定字节数、仅自身哈希置 64 个零的规范 JSON 求 SHA-256。实际落盘清单的完整 SHA-256 见下及日志。verify 在包内隔离重建并逐字节比较。清单校验不是数字签名。--force 遇额外文件也拒绝覆盖。请在无并发写入的专用目录执行。

## 文件回读（相对路径 | UTF-8 字节 | SHA-256 | 首行）

    acceptance.py | 10234 | 99a8384fa3d20195850fe4b8428120282b1db877dea3503c6eaba138373e9b61 | """SYNTHETIC | Offline acceptance, run from this directory with python -B -X utf8 acceptance.py."""
    domain_mismatch.py | 13961 | c386581c13df4ab4e496a6e570a21e50282697618b81d63f88a3e0c9738e1b15 | """Offline citation diagnostics. Python 3.10+."""
    guard.py | 2610 | 1874958248d529b1f37cbf6c55d8b3faaf9131ce4ebcf3f668b78f4483a5bf99 | import sys
    parent_check.py | 768 | e751a4d709e53419d062b48c49c62efc24158181d7a4f6b147dc25490e09eb01 | """SYNTHETIC | run unchanged parent suite with local scratch space."""
    rollback.py | 1147 | 170cefadf117e3c0c3f8386f9c261e04b4f68d91386544892374e0e08be89efd | """Conservative cleanup: no recursive removal, no unlisted targets."""
    test_domain_mismatch.py | 7658 | 466b3d2c3cb8ea34cc37661e5c1af7fd9f2a1e8c33033105e4577dac6cb189f5 | """SYNTHETIC | Offline contract tests."""
    example/citations.csv | 26951 | 578619b5dd381cbc0e4b08608bfb0861dd407a39822dcc0efda2f2c217218489 | citation_id,platform,domain,domain_grade,content_grade,citation_exists,visible_adoption,dataset_mode
    example/out/mismatch_manifest.json | 1071 | 19a04d6a3a3bc7d734b186a60150ef24a8515bd655345e1f32207cb505bd7526 | {
    example/out/mismatch_report.html | 10055 | ecc8ff01af7957145f4eb245aef09ed33380cbcf5ae83da1e6a8be964f1f6169 | <!doctype html><html lang="zh"><meta charset="utf-8">
    example/out/mismatch_summary.json | 27015 | 3d69c81cbb426cc80c6df2d3f2a93217cd923ab99e862943d4f5256f5922dc8d | {
    example/out/mismatch_tables.md | 5697 | d2b4133e1e1bfa3cf73ac75e4071008db7a2b98de8ee670276a9f878c532c352 | # SYNTHETIC | 四平台引用评级漂移
    example/out/mismatch_tables.tex | 6173 | 00abd31f993f3bbadc082bac4c98ebadcd930b4db058011fdff01bd0424a7e1f | SYNTHETIC | 四平台引用评级漂移\par

报告自身的回读记录见 domain_mismatch_verification.log；日志最终摘要由验收命令输出。

验收记录结束 · SYNTHETIC

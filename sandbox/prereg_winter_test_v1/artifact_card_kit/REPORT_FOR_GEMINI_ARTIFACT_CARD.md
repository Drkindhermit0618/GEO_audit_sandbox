# artifact_card_kit 离线验收报告

分支 exp/winter100-dev。仅新建本包，未提交、未推送。结论：合成规格的离线功能验收通过；不代表独立审查放行、会议官方认证或寒假实测结果。

## 可复核结果

|项目|首轮|终轮|
|---|---|---|
|包内 unittest|34/34|34/34|
|父目录 runpy 执行 verify_p1.py|33/33|33/33|

两轮均零失败、零跳过。父目录运行时将 TemporaryDirectory 与 tempfile.tempdir 指向本包；最终仅保留 example 和 example/output 两级子目录。baseline.json 在源码写入前建立，逐文件核验（新增、删除、变更）：保护文件 620 份 [0,0,0]，父目录既有文件 234 份 [0,0,0]。两组含交集，不相加。

Python 使用 -I -B -S -X utf8 与 sys.addaudithook，socket.* 事件 0；无 API 请求，实际费用 ¥0.00。父套件输出的预算、模拟调用次数不计作实际请求。离线钩子负测直接传入模拟事件并使用独立计数器，未创建 socket。日志保留合并的 stdout/stderr、退出码、首轮与终轮及源码补丁。

## 示例与闸门

SYNTHETIC，14 条：PASS 7（仅检查卡片文本，§1–§6 按六模块顺序定位）、PENDING_WINTER 5、NA 2。待补：种子与环境、查询聚类区间、仲裁前一致性、账单、误拦及正常题正确率。预算与算力均为 0，κ 门槛 0.8 非实测值。团标归属及团队贡献、受控防御与隔离声明通过文本校验。采用任务指定的固定中文声明，不在线核实标准或证据；规则检查不代替人工事实核查。NA 缺说明为 WARN。

示例 audit → build → verify 均返回 0；再次 build 返回 2。回滚预览不改字节，实际清理后目录为空，重建及复验通过，8/8 文件与首次逐字节及 SHA-256 一致。独立负测保留编辑稿及额外二进制文件，前后 SHA-256 相同。强制覆盖须清单有效、文件集及摘要匹配；验真还对照源规格重建。清单校验和不含自身字段，不能代替签名。仅在无并发写入环境运行。

路径以包为根，拒绝越界、穿越、链接与重解析点。Windows 创建真实符号链接遇 WinError 1314，故模拟 is_symlink，并模拟含 st_mode 的目录与文件重解析点，未声称完成真实链接验证。HTML 检查 CSP、无外链脚本及打印规则；TeX 仅验证转义，未安装或调用排版引擎。仅使用合成示例，未运行真实数据模式。

## 使用（在包目录执行）

```text
python -B test_artifact_card.py
python -B card_cli.py audit --spec-json example/synthetic_spec.json --report-json example/new.json --report-md example/new.md
python -B card_cli.py verify --spec-json example/synthetic_spec.json --output-dir example/output
python -B rollback.py --output-dir example/output --dry-run
python -B rollback.py --output-dir example/output
python -B card_cli.py build --spec-json example/synthetic_spec.json --output-dir example/output
```

audit 只写新报告；默认 build 不覆盖非空目录。示例即字段模板，kind 区分 document、winter、measurement、exercise。实测通过还要求真实模式与 executed=true。卡片与清单供 ACL / KDD / NeurIPS 通用自查和大创结题材料整理，不替代各会当期表格。

## 文件清单

相对本包；原始字节 SHA-256。报告和日志为证据容器，避免自引用：报告摘要见日志，日志终值由最后的独立回读命令输出。

|相对路径|字节|SHA-256|
|---|---:|---|
|baseline.json|111382|c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1|
|card_cli.py|3928|df9a014e33b16ad9fbf682618e1272963d69bb704cddca59f9a178892dd5a47d|
|card_engine.py|10170|58663f9c24614c35be8a093e17b61a36b6044fba314c750652bd46bdb10debca|
|example/audit.json|227|a07d0d69215858d014e9dd38eaec9f4f0936626db17260ee92ff939a6c68d90e|
|example/audit.md|105|87e577943a40f3e7c40560c88c4872268c73673bb213452a45c37815e95cb0d6|
|example/output/artifact_card_manifest.json|925|460236767e4ba40f23e7bcd25c5219b5f3e4f33cdcbcae4461d27adc67c0890b|
|example/output/artifact_card_summary.json|694|6906502710f1ed2ca93506ffd2dd409b9f1694fbcf77252974780605061f9d0b|
|example/output/dataset_card.html|1735|3d6ccc1f9e14b100815a771dcf0effdf39b1aaecfef070197814e85ababa85a9|
|example/output/dataset_card.md|1092|729f7f91805b32614639f7f5b2ce2bead883c25b9268b2adea0bf7f8caff3d80|
|example/output/dataset_card.tex|1243|f0c8e0b435b7fa26bd56052e06d29b1cc19951dad40727e85f338baf3c281218|
|example/output/reproducibility_checklist.html|2702|c55854a82165ebc3c28a412266c692350146445b5cc4ce37feae590aa30a913a|
|example/output/reproducibility_checklist.md|1462|498b4bba44dd93b180ee666986ff07a0395774e671f0a44ab6c5e3ded615f768|
|example/output/reproducibility_checklist.tex|2100|2ab0bf123faecc8c60326f2c6dcb6adfdbf3bc26c46770a9eeef493632c09436|
|example/synthetic_spec.json|3377|6805732ddeaa12c9772c101f1e5f89ca7bf23062b83a6e43d6e008737934f9eb|
|rollback.py|1018|8176c5182af5bce729e9535a43a77f1de725ad6e6dfe035fb903b65b09d25d49|
|test_artifact_card.py|7281|6e64945a925e7b4f5c9ee9bd291dfefd155789dc5b7592701ca418a497703a60|

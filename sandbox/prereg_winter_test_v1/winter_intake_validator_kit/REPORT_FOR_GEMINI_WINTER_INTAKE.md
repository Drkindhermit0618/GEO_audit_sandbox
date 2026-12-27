# 第 26 套｜寒假实采数据入口安检与清洗审计器

PRE_COLLECTION_INTAKE / SYNTHETIC_REHEARSAL

A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026。豆包、DeepSeek、腾讯元宝、千问四平台 2,160 条引用与 Winter100 100 题均为寒假待采入口；当前仅使用刻意构造的合成样例演练，不含任何真实采集数据。

## 验收结论

exp/winter100-dev 上本包离线自验通过，不代表独立审查或实采放行。CPython 3.12.14 标准库，本包 63/63、父级 33/33，均零跳过。父级脚本与开发夹具 226 件按 baseline.json 复制前后核验，在随机临时目录运行后清除。socket.events: 0，socket_events=0，api_calls=0，¥0.00；无 pyc、临时残留。

|比较（删除、新增、变化）|保护 620|既有父级 430|
|---|---|---|
|开发前→验收前|[0,0,0]|[0,0,0]|
|验收前→验收后|[0,0,0]|[0,0,0]|
|开发前→验收后|[0,0,0]|[0,0,0]|

- pass.jsonl → PASS；quarantine.csv → QUARANTINE；reject.csv → REJECT，命中全部八类。仅报告行号、原因和修复建议，不回显原文、不自动改表。
- 五件套逐件追加或缺失，四入口 40/40 次退出 2 且拒绝后内容不变。重复构建 2；合法强制构建为幂等核验，退出 0；verify 0。清单自哈希排除 self_sha256 后按 guard.encode 序列化。
- 临时副本 dry-run 不删；回滚仅删五件，保留 note.txt、other.bin；重建 5/5 字节与 SHA-256 相同。
- 沙箱 os.link 首次 WinError 5，获准后沙箱外重跑 hardlink REAL。符号链接创建权限不足：symlink WinError 1314 SIMULATED，仅 lstat 模拟，未实测真实符号链接。
- 首轮验收器误判 Windows CRLF，已归一化输出；其后修正动态测试重名，60 项增至 63 项。原始失败与复跑见 winter_intake_verification.log。

## 复现与入口约定

在本包目录使用 CPython 3.12，PowerShell 设置 `$env:PYTHONHASHSEED='0'; $env:PYTHONOPTIMIZE=$null`。以下每行均用同一解释器，验收日志追加；真实硬链接需要系统权限。

```
python -B -X utf8 cli.py verify
python -B -X utf8 cli.py build --force
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
python -B -X utf8 acceptance.py
```

调用 intake_validator.validate(path, kind)，或 audit(bytes, 'csv'/'jsonl', kind)。CSV 无 BOM，JSONL 每行一个对象，值用字符串。每份表独立判定，跨分区、跨平台比对须合表；不替代正式题库全量验收。

- citation：query_id（Q001 起）、platform、citation_slot（01 起）、capture_date、mode 或 version、grade、u_reason（U 必填）、domain、partition（train/calibration/holdout）、answer、url。参照 example/quarantine.csv 表头。跨平台同题相同答案或整组 URL 相同需人工复核，不据此推定意图。
- winter100 / blind：id 或 query_id（W001–W100）、question；不放平台及锚定信息。若附网站域名需同时填 partition。JSONL 示例见 example/pass.jsonl。
- 疑似串贴、可规范化域名先隔离；重复键、跨区、泄露、无依据的 U 等拒收。PASS 只表示通过入口规则，不证明事实准确或采纳。

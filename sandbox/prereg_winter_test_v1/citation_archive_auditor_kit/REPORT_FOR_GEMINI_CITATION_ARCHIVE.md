# 第 30 套｜引用归档与漂移离线审计验收

PRE_COLLECTION_ARCHIVE / SYNTHETIC_REHEARSAL

分支 exp/winter100-dev，HEAD 5a874e2abc4d2979ba6134f77685cfbebbc000ce。仅新增本包；本次为实现自测，不代替独立审查或正式采集。

按项目给定口径，A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026（本次离线未核对标准原文）。豆包、DeepSeek、腾讯元宝、千问的 2,160 条引用尚未采集。所有 URL 与快照记录均为 .invalid 域名合成演练，严禁网络请求。

## 验收结果

- CPython 3.12.14 标准库。本包 80/80、父级 verify_p1.py 33/33，均零跳过。父级 227 个脚本与夹具逐件核对 SHA-256 后在本包随机临时目录执行，已清理。socket.events: 0，api_calls=0，¥0.00；无 .pyc 和临时残留。
- 保护 620 文件、既有父目录 477 文件：开发前→验收前、验收前→验收后、开发前→验收后，两组各三次 [删除, 新增, 变化] 均为 [0, 0, 0]。遍历前排除三个并行包及禁读目录。
- build 首次 0、重复 2、build --force 0、verify 0。逐件追加或缺件 × verify、强制构建、试回滚、真回滚共 40/40 返回 2，拒绝前后字节、修改时间与文件标识不变。试回滚不删；真回滚只删五件，保留 note.txt、other.bin；重建 5/5 字节及 SHA-256 一致。
- hardlink REAL：沙箱 WinError 5 原始记录保留，获准后沙箱外重跑成功。symlink WinError 1314 SIMULATED：系统未授权创建符号链接，四入口仅用受控 lstat 模拟，不宣称实测。
- 首次 PowerShell 管道语法错误未执行 Python；首次父级回归副本漏复制 clean_dev_v1/cases.jsonl，2 项报错。补齐副本后重跑，原失败均见合流日志。

## 合成口径

9 条引用，规范 URL 8 个，按引用计数。404 失效 1/9，不可读 U 4/9，高漂移 2/9，含未覆盖网站的全部 U 为 5/9。若已判定错配 m 条，边界为 [m/N,(m+U)/N]，宽度 5/9；不能据此推断实际平台错配率。24h、168h 均用严格大于；仅标记时间风险，不证明内容已改变。跨域重定向 1 条需人工复核。哈希检查针对记录格式，未获取真实网页。

## 复现（在本包目录，PowerShell）

```powershell
$env:PYTHONHASHSEED='0'
python -B -X utf8 cli.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
python -B -X utf8 cli.py build --force
python -B -X utf8 acceptance.py
```

使用 CPython 3.12，不加 -O。清单自哈希以删除 self_sha256 后的排序、两空格缩进、UTF-8、LF 结尾 JSON 为输入。五件套在 example/out/。全量记录与各文件回读见 citation_archive_verification.log；日志自身最终摘要单独给出，避免自引用。

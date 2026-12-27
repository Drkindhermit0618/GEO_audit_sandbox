# B 级原文网页快照一键算指纹与 100 题防贴错核对器｜离线验收
在 exp/winter100-dev 上，仅用合成题本和快照验证 W001–W100 的指纹、回填与双签核对。未提交、推送或读取封存题集。

## 结论
- Python 3.12.14 标准库。新增 13/13、既有 verify_p1.py 33/33，无跳过。socket 审计事件 0，模型 API 0，实付 ¥0.00。旧回归打印的预算为模拟估算；通过 runpy 原样运行，仅将 TemporaryDirectory 重定向到本包。
- index：五种扩展名混排，100/100 唯一非空，按题号输出。fill-review：倒序、引号、逗号、换行和空格保留，另 31 列及后四段逐值相等。空字段生成摘要和四个分隔符。verify：CSV / JSONL 均 100/100，退出 0。
- 缺件、W005 双版本、零字节、摘要差一位、跨题同件、规范化重名、非法日期等均落盘报告并返回 1。冲突时索引与回填拒绝；已存在输出返回 2，字节未变。Windows 无创建符号链接权限，链接分支采用模拟重解析点测试，非真实链接实测。
- 五目录 10+101+100+385+23 加协议共 620/620，父目录递归排除本包 63/63（两组均含协议），路径集合与逐文件 SHA-256 一致。临时目录全部清理。回退演练移除两个副本，协议逐字节相同，SHA-256 为 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。
- 日志第 2 行为两组原始清单，末段含新增文件差异和回读。首次基线命令的解释器路径转义错误，退出 1，未执行 Python；纠正后才建立基线。

## 使用（在工具目录执行，路径替换为授权本地路径）
~~~powershell
python -B snapshot_tool.py index --snap-dir snapshots --out-csv index.csv --out-json index.json
python -B snapshot_tool.py fill-review --questions questions.csv --snap-dir snapshots --out filled.csv
python -B snapshot_tool.py verify --questions filled.csv --snap-dir snapshots --out-md check.md
python -B snapshot_tool.py verify --questions questions.jsonl --snap-dir snapshots --out-md check-json.md
python -B test_snapshot_archive.py
python -B rollback.py
~~~
快照平铺，题号大写，扩展名 html/htm/mhtml/pdf/txt 不分大小写。请使用静态本地目录，不要并发改名或写入。index 用 stdout 和可选 JSON 列出缺失、空件、冲突及重复；回填要求题号齐全且快照无异常，不替代双签。若原签名已有摘要，建议先 verify 留存差异再回填。仅显式 rollback.py --apply 且分支、目录、协议与两脚本指纹一致才删除工具和测试，保留其余三件。

复核格式：64 位小写十六进制|YYYY-MM-DD|非空条款|审员甲|审员乙。审员按 schema 的 NFKC、casefold、仅留字母数字规则规范化后须非空且不同。指纹一致只证明字节对应，不证明来源真实、条款适用或签名身份；仍须人工复核。

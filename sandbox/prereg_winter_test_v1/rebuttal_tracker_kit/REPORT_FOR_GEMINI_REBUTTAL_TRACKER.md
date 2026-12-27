# GEO 评审意见追踪包｜离线验收

本包用于大创评审与学术审稿的逐条追踪、证据绑定、返修安检和点对点回复信导出。

## 本机结果

分支 exp/winter100-dev，Windows，CPython 3.12.14，仅标准库。所有新增文件均在 sandbox/prereg_winter_test_v1/rebuttal_tracker_kit/。未提交、未推送，未读取独立测试集。以下是工程自测，不代替团队独立审查。

- python -B -X utf8 test_rebuttal_tracker.py：31/31；父目录 verify_p1.py：33/33。两组退出码均为 0，无失败、无跳过。
- 父回归通过 runpy 执行原脚本，将 TEMP、TMP、TMPDIR 和显式传入 TemporaryDirectory 的目录重定向到本包。无临时目录残留。日志中父回归的金额为模拟预算，不是实际支出。
- 入口及测试加载 sys.addaudithook 阻断 socket.*。socket 事件 0，API 0，实际费用 ¥0.00。
- Windows 实际创建符号链接时返回 WinError 1314。随后用受控 Path.is_symlink 模拟，证据绑定拒绝并返回 2。未验证真实链接创建成功。
- 端到端脚本实跑：初始化 0 → 重大意见未收口安检 1 → 绑定证据、回复并解决 0 → 复核 0 → 导出 0。独立副本先预览后清理，手改文件 SHA-256 前后一致。模拟摘要写失败时台账恢复到原始字节，清单复核通过。

## 写前与写后

复用 suite_health_kit 的 protected() 口径：协议与 materials/dev、materials/dev_winter、materials/dev_winter_v2、dryrun、runs。父目录递归核对，排除本包。baseline.json 依次保存两张相对路径到 SHA-256 的映射。

范围 | 写前 | 写后 | 新增 | 删除 | 变更
---|---:|---:|---:|---:|---:
保护清单 | 620 | 620 | 0 | 0 | 0
父目录既有文件 | 143 | 143 | 0 | 0 | 0

## 使用方法

从本包运行。输入为 UTF-8 CSV 或 JSON 对象数组，字段 reviewer、item_no、severity、category、comment。审稿人采用 R 加正整数，题号为正整数，同一审稿人内不得重复。严重度 MAJOR 或 MINOR；类别 methodology、experiment、boundary、writing。

~~~text
python -B -X utf8 rebuttal_cli.py init-review --input reviews.csv --out-dir work
python -B -X utf8 rebuttal_cli.py update --ledger work/ledger.json --id R1-01 --status RESOLVED --owner 张三 --response 已补充抽样限制 --manuscript-ref §2 --evidence notes.txt --evidence-root evidence
python -B -X utf8 rebuttal_cli.py audit --ledger work/ledger.json --evidence-root evidence --out-dir check
python -B -X utf8 rebuttal_cli.py export --ledger work/ledger.json --out-dir letters
python -B -X utf8 rollback.py --out-dir letters --dry-run
python -B -X utf8 rollback.py --out-dir letters
~~~

证据根默认是台账所在目录；建议独立存放，更新和复核使用同一根。多文件用逗号分隔，重新绑定替换该条证据列表。台账目录不要放额外文件。目录非空默认拒绝，只有同类、完整且指纹一致的生成目录可用 --force。回滚只清除未改产物和清单，不删除目录。清单用于本地一致性检查，并非数字签名。单文件原子替换，写入异常时恢复已替换文件；请勿并发写同一目录。

安检返回 1 表示有阻断，2 表示参数、路径或产物校验等错误。重大意见 OPEN 或 IN_PROGRESS 时四份导出均带草稿警告。DEFERRED 需说明理由，完成率只计 RESOLVED；所有空回复均阻断。超纲检测为关键词筛查，仍需人工核对原文与证据。导出不代替安检。TeX 仅检查转义与结构，未调用排版程序，中文排版需本地字体支持。

## 文件指纹

相对本包路径 | 字节 | SHA-256
---|---:|---
baseline.json | 85547 | 9b19e3083e853a740a2d334209f7d5b70c5acf69e1d89235daba282742027732
rebuttal_cli.py | 11150 | de075f8634c80e6b6187ddcc69e397c57125fd127313fb4859c3754e2dd5a19a
rollback.py | 647 | e7408a31165e8a1eba6748039db718606ece3ed86875dfe07efa63f54d7c3b4d
storage.py | 4036 | 41e1527825900ea59de8d80495f0a785e1dc0d38ceb7e3bfa286f4b2a7accade
test_rebuttal_tracker.py | 9781 | 0a6f83be8c40525a4e713fba2b8e634dfb484985f63bf58458de33939a330e9e

报告结束：命令、标准输出、标准错误、退出码与回读记录见 rebuttal_tracker_verification.log。

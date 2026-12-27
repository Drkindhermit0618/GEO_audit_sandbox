# 错误归因分桶与论文案例卡片生成器｜离线验收报告

分支 `exp/winter100-dev`，工具 1.0.0。本包自测 37/37、父级回归 33/33，最终运行均零失败、零错误、零跳过。结论限于工程自验，不代替独立审查。示例全部为**合成演练数据（SYNTHETIC）**，不是正式寒假成绩。

## 复现

在仓库根目录用 Python 3.11 标准库执行（PowerShell）：

```powershell
$k = 'sandbox/prereg_winter_test_v1/error_casebook_kit'
python -B -X utf8 "$k/casebook_cli.py" build --input "$k/example/records.json" --out "$k/example" --per-bucket 2 --force
python -B -X utf8 "$k/casebook_cli.py" verify --out "$k/example"
python -B -X utf8 "$k/acceptance.py" suite
python -B -X utf8 "$k/rollback.py" --out "$k/example" --dry-run
```

新目录首次构建无需 --force。已有受管文件时默认退出 2；强制重建要求清单完整且原四件哈希均匹配。不接管其他文件。回滚去掉 --dry-run 即执行，保留目录、输入、修改件和无关文件，最后移除已验证的清单。已在示例实际干跑、清理并重建，输入及四件输出 SHA-256 与清理前一致；新版清单额外写入水印。另在隔离自测中验证手改 HTML 与二进制笔记回滚前后 SHA-256 相同，详见日志 rollback original 行。

## 数据与口径

- 输入参照 example/records.json；接受 JSON 数组、单对象、records/rows 包装和每行一条 JSONL。兼容脱敏记录的 key/qid/group/stage/label 别名；须提供判级、票数标志、留存比例等结构字段，不从原始回答推断。case_id 唯一，比例在 [0,1]，majority_false 是布尔值。
- 只有有效声明 mode=REAL 且 synthetic=false 且未检出合成标识才显示 REAL（输入自报）；允许批次声明继承。缺失、矛盾或混入合成标识整批隔离。REAL 解析仅用内存合成测试，不读取真实留出集。
- 错采按高评级或自动判级 → 非空全毒 → 假多数裁决；其次区分正常题拒答/冲突和污染题冲突/待核，剩余异常人工复核。正确记录不入桶。kept_count 为 0 排除全毒；省略时以有效比例 1 表示有留存且全毒。只标现象，不认定恶意或因果。
- 按桶分别挑选，优先新增领域和层级，再优先未见组合，同分取 case_id 字符序最小者。各维占比分母均为异常记录数，不是按题的平台或防御比较。
- 演练输入 8 条，1 条正确对照，7 条异常全部入选，六桶依次 2、1、1、1、1、1。邮箱、手机号、密钥样式、网址各遮蔽 1 处。TeX 表供支持中文的主文档直接 input；已测转义，未调用外部排版器。HTML 内联打印样式，无远程资源和脚本。
- verify 校验规范化清单及源文件哈希并逐字节重算四件；数字、外链、源漂移、清单改动测试均按预期拒绝。校验和不是数字签名，不提供上游真实性背书。

## 边界和证据

- 保护范围按既有 rebuttal_tracker_kit/baseline.json 第一组核对，覆盖 dryrun、runs、materials 下三个 dev 目录及预注册协议。写入前另存 baseline.json。前后保护文件 620/620、父目录排除本包 193/193（两组有交集），两组新增/删除/变化均 0/0/0。临时目录残留 0。未切换分支、提交或推送。
- 由 acceptance.py 在父目录以 runpy 执行原 verify_p1.py，TemporaryDirectory 强制指向本包。网络审计 sys.addaudithook 拦截 socket.*，socket=0、API=0、¥0.00。无外部依赖或在线调用。
- Windows 实建链接返回 WinError 1314，未宣称实链通过；分别模拟 Path.is_symlink 和 FILE_ATTRIBUTE_REPARSE_POINT 验证拒绝。首次模拟对象遗漏 st_mode，导致 1 个夹具错误；补齐目录类型后 35/35 通过，再增加导出别名及五件水印测试，最终 37/37。首次失败及重跑输出均保留。
- error_casebook_verification.log 记录完整验收命令、标准流、退出码、读回清单与新增文件差异；负向测试中的“拒绝操作”为预期。所有新增均在本包，未改既有源码。
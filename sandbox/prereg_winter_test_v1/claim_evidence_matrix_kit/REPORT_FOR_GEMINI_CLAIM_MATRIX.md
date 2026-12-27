# 第 25 套｜论文逐句事实与防越界核对器
SYNTHETIC_REHEARSAL / CLAIM_EVIDENCE_AUDIT

exp/winter100-dev · 仅本包新增。合成演练句，非真实论文结果。15 句中 7 句未命中、8 句标记，覆盖六类。规则按句匹配，不能替代人工核查上下文、否定和跨句指代。

A/B/C/D 信源分级归属行业团体标准 T/CAPT 026—2026，非团队自创。豆包、DeepSeek、腾讯元宝、千问四平台 2,160 条引用为寒假计划位，尚未采集。路线 B（3,188 次调用、96 个开发情境、¥2.84）仅限开发集，不是正式留出集或跨平台泛化结论。

## 离线验收
- CPython 3.12.14，标准库。单测 69/69；本包随机临时目录内校验并复制 226 份脚本及夹具，verify_p1.py 33/33，均零跳过。socket.events: 0；api_calls=0；¥0.00。临时目录和 pyc 残留为零。
- baseline.json：保护 620、既有父目录 430；开发前→验收前、验收前→验收后、开发前→验收后，两组 [删除,新增,变化] 均为 [0,0,0]。排除三个并行包及封存目录。
- 在独立副本测试：重复 build 退出 2，完整包 --force 幂等校验、verify 均 0。逐件追加和缺件 × 四操作共 40 次拒绝，均为 2，内容未改。预演不删，真回滚仅删五件，保留 note.txt 和 other.bin；重建 5/5 字节与 SHA-256 一致。交付目录 build 和 verify 均为 0。
- 首轮沙箱 os.link 被系统拒绝（WinError 5，原始输出 sandbox_winerror5.log）。获准后沙箱外 hardlink REAL；symlink WinError 1314 SIMULATED，仅模拟 lstat 并验证四个操作的拒绝分支，没有真实符号链接通过记录。
- 自哈希：去掉 self_sha256 后按键排序，UTF-8、无 ASCII 转义、无多余空白和末尾换行。校验按当前源码与示例重算全包，不提供源码签名。日志末尾列出各文件回读和日志追加前摘要，最终日志摘要另见交付消息。

## 使用（本目录 PowerShell）
```powershell
$env:PYTHONHASHSEED='0'
python -B -X utf8 acceptance.py
python -B -X utf8 cli.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
python -B -X utf8 cli.py build --force
python -B -X utf8 claim_auditor.py example/sentences.md
```
最后一条因含反例预期返回 1。可换成 .tex 或 .md；Python 调用 audit(文本列表)。数字证据在句末标点前写 [PLAN] 或 [DEV-B]，不跨句继承。此为工程自测，未作独立审查或正式实验放行。

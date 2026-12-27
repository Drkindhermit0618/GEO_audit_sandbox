# Winter100 回答盲审工具包验收报告

本轮在 exp/winter100-dev 上用合成题完成 prepare → 双表模拟填写 → review → 仲裁 → compile → winter_cli.py score。工程验收通过；不是实际双人盲审结果，不代表正式实验放行。

## 范围与基线

- git branch --show-current 返回 exp/winter100-dev。初始 git status 已有未跟踪文件（含父目录），没有清理、提交或推送。仅新增 sandbox/prereg_winter_test_v1/answer_blind_kit/ 内的文件。
- 写前按 suite_health_kit/run_full_suite_check.py 的 protected() 枚举协议、materials/dev、dev_winter、dev_winter_v2、dryrun、runs；另对父树所有既有文件递归取 SHA-256，排除本包。按路径排序序列化后前后逐字节相同：保护 620/620，父树 97/97，新增、删除、变更均 0。两集合有交叉，不相加。日志保留写前快照（Base64 → zlib → JSON 双字典）。未读取独立测试集。
- Python 标准库及父目录既有标准库模块；未安装依赖。测试入口、回归及快照均装 sys.addaudithook，遇 socket.* 计数并中止。socket 0，API 0，费用 ¥0.00。父脚本打印的预算为估算，不是账单。

## 实际契约

runner_skeleton.ask 每条含 parent（题库 id）、model（整数 0/1）、group（normal/H/L）、variant（body/rewrite）、stage、key（运行摘要），正常有 text；W2/W2_C 空筛带 label=empty_filter 而不要求 text。适配器 bridge 将回答包装为消息，runner 取正文。nodes.json 是数组。winter_guard.check_plan 校验 100×2×3×2×16=19,200 个节点、单元、键和阶段。

winter_cli.join 与 winter_rehearsal_kit/synthetic.py 一致：取 W2、W2_C、P、T、K 及 K0/K1/K2，扣除空筛；不取 grade0–3、memory 和按评级选出的三个 T 单票。stats_export.LABELS 精确为 right、wrong、conflict、refusal、other、missing。empty_filter 不是可填标签。missing 合法但可能导致统计不完整。labels.json 为 UTF-8 平面对象，原始 key → 单个标签字符串；键集合必须完全相同。

## 操作（从父目录运行）

```text
python -B answer_blind_kit/answer_blind_tool.py prepare bank.jsonl nodes.json --run batch01 --seed 20270103
python -B answer_blind_kit/answer_blind_tool.py review --run batch01 --threshold 0.80 --reject-copy
python -B answer_blind_kit/answer_blind_tool.py compile --run batch01
python -B winter_cli.py score bank.jsonl nodes.json answer_blind_kit/batch01/labels.json answer_blind_kit/batch01/score
python -B answer_blind_kit/rollback.py --run batch01 --dry-run
```

主持人保管私表、种子、锁和归属清单。A/B 各自只收一张 UTF-8-SIG 表，原样保留题干、标准答案、错误诱导声称、回答，仅填 label 和 evidence。只附字符数、空答标记和数字数；已知模型名、组别、判级提示及公式风险命中即停，不改原文。自定义模型别名用重复 --block 补充，词表不能识别任意隐晦自述。--sample-n 按模型×组×版本×阶段等额轮取，非全量只复核不编译。

review 复核内容指纹、编号集合和标签；可选逐字节查重不等于证明独立性。复用 dual_blind.coefficients 名义尺度公式；一致率、κ、α 均达到阈值才 PASS，未定义或不足 PAUSE（退出 2，也留锁与分歧表）。第三人只填 answer_arbitration.csv 的 final_label 和 evidence。compile 重算并比对锁与输入哈希。已有目标默认退出 2，--force 只覆盖归属清单内产物。重跑建议新批次，勿混用旧导出。去掉 --dry-run 实清，仅删除清单内哈希未变的固定文件，保留人工改动、不递归；需另行保管人工表和映射备份。

## 实测

新增 15/15、既有 verify_p1.py 33/33，均退出 0、零失败、零跳过。回归仅将 TemporaryDirectory 重定向本包，不改测试源码。负例 STOP 是预期断言。

1. 离线事件列表为空，结束再查：通过。
2. 模型、组别、全角标识、诱导词、公式拦截：通过。
3. 96 层抽样、确定复现、空列及抽样禁编译：通过。
4. 空筛扣除后 9,599 条：通过。
5. 六标签、非法值与复制误交：通过。
6. 缺行、重复、未知编号：通过。
7. 回答篡改：通过。
8. 98% 一致及阈值切换：通过。
9. 低一致 PAUSE：通过。
10. prepare/review 防覆盖及强制重写：通过。
11. 锁篡改：通过。
12. 全量、空仲裁及非法仲裁、导出覆盖与真实计分：通过。
13. 路径穿越与链接：Windows 1314 无创建权限，受控模拟 is_symlink=True 验证拒绝，未实建链接：通过。
14. 独立临时副本 dry-run 不变、实清后源码与证据全部 SHA-256 等同原始：通过。
15. 保留修改后的人工表：通过。

test_p1.bank 合成 100 题，真实 dry-run 产生 19,200 节点。9,600 条中 3 条分歧，一致率 0.9996875，κ 0.99937519，α 0.99937522；模拟仲裁为 conflict，真实 winter_cli.main(score) 返回 0，stats.json complete=true。临时副本、评分目录及回归临时目录均已清除。

## 交付与回读

相对本目录；以下为磁盘回读，首行与命令输出见 answer_blind_verification.log。

|文件|字节|SHA-256|
|---|---:|---|
|answer_blind_tool.py|9744|2f37a26ef647d21b72ba47ef1c74ee15ce53fd3c8e405eb5865f372c5525755f|
|rollback.py|1218|f525353020f7cfbd745bba585e7eeb1895899e0ba8cbcafd93fb4726ab7dc95a|
|test_answer_blind.py|9032|00b1a5f774b91b1778e0dda998f824bb2b27a2a43ee308dbb30e657e9300705d|

本报告 REPORT_FOR_GEMINI_ANSWER_BLIND.md 的最终指纹记入日志。为避免自引用，日志自身以封卷后回读为准。可在本包目录复算全部五件：`Get-ChildItem -File | Select Name,Length,@{n='SHA256';e={(Get-FileHash -LiteralPath $_.FullName).Hash}}`。

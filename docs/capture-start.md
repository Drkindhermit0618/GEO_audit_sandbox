# 10 分钟上手采集操作指南

## 队友：只用浏览器，不用写代码

1. **领任务（1 分钟）**：保存负责人给的 `capture_form.html` 和一份任务 CSV，例如「腾讯元宝_T1」。核对平台与窗口。等负责人确认采样时间再提问。
2. **打开（1 分钟）**：双击 HTML，选择任务 CSV。工具不联网，不代你提问。题干为空时按题号查冻结题单，不要改写。
3. **录一题（5 分钟）**：填成员和账号代号（如 A01、U02，不填真名、密码），选网页或 App，填实际模型与模式。粘贴回答全文；按显示顺序粘贴链接，每行一条，重复也保留，没引用就留空。
4. **存图（1 分钟）**：避开个人信息，按页面指定名称保存 PNG，例如 `腾讯元宝_T1_F-K01.png`。浏览器不会替你截图。
5. **交回（2 分钟）**：逐题点「下一题」。中途休息点「保存草稿 CSV」，回来重新打开草稿。全部完成点「导出交回 CSV」，把这一份表和所有截图私下交给负责人。**别用 Excel 双击 CSV**，回答可能被当成公式。不要上传到 GitHub。

也可只填同名 Excel 的「采集」页：看「填写说明」，粘贴纯文本，链接用 Alt+Enter 分行。不要同时交两份。收到纠错清单时，按文件名与表格行号修改再交。

## 负责人：仓库根目录运行

所有材料放在已忽略的 `collector/local/`。题库按[质控规范](capture-qc.md)准备 UTF-8 CSV：必需 `question_id,scene`，可加 `question_text` 显示题干。每次用新输出目录。

```sh
python -m analysis.collector_pack split --bank collector/local/bank.csv --out collector/local/tasks
```

分发四平台 × T1/T2 各自的 CSV 和 [离线工具](../collector/capture_form.html)，或对应 Excel。把 PNG 平铺到 shots 文件夹，命令末尾依次列出所有交回表：

```sh
python -m analysis.collector_pack merge --bank collector/local/bank.csv --shots collector/local/shots --out collector/local/run1 collector/local/甲.csv collector/local/乙.xlsx
```

失败看 run1/errors.md，改好换 run2 重试。完全相同的记录只记一次；同平台、窗口、题号的不同记录须人工核对。可分批回收，漏题看质控报告。T1/T2 转成 R1/R2，腾讯元宝转成元宝。

```sh
python -m analysis.collector_pack fetch-snapshots --run collector/local/run1 --dry-run
# 负责人批准后才执行下一行
python -m analysis.collector_pack fetch-snapshots --run collector/local/run1 --interval 2
python -m analysis.capture_qc --bank collector/local/bank.csv --answers collector/local/run1/answers.jsonl --snapshots collector/local/run1/snapshots.jsonl --rho 0.15 --out collector/local/qc1
```

**先预检，再补抓，最后质控。** 合并后的 snapshots.jsonl 只是「未抓取」索引，直接做 QC 只能看覆盖率，不能推断死链。预检核对回答编号、引用序号和网址，不联网、不写文件。

补抓仅访问公开引用页，不向平台提问或调用模型。按窗口和原始 URL 去重，保留所有引用位置；同主机默认至少间隔 1 秒。每组完成后原子更新同目录 snapshots.jsonl，不改 answers.jsonl。成功记录状态码、最终网址、正文摘要和哈希；超时或 HTTP 错误记入 error，继续下一组。中断后原命令重跑会跳过成功项，重试失败和未抓取项。不要并发处理同一目录。

确认没有「未抓取」并核对失败项后，再用同批文件按[质控规范](capture-qc.md)计算有效引用率、生成盲标材料。ρ 为示例；重做 QC 请换新输出目录。

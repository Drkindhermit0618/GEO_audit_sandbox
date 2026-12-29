# Winter100 人工审核工作台

在 exp/winter100-dev 仓库根目录使用 Python 3.10+（已测 3.12），仅标准库：

```powershell
cd research_deliverables/human_audit_studio
python -B test_audit_studio.py
python -B studio.py
```

浏览器打开 http://127.0.0.1:8766/ 。端口冲突可用 `python -B studio.py --port 8767`。Ctrl+C 停止。只绑定本机；单人单实例使用，不要多窗口并发录入。工作台不会联网探测、抓取或调用模型；手动打开出处链接会访问对应网站。

## 操作与口径

- 题目：按 data_sourcing/human_review_and_provenance/review_22_questions.md 的顺序，从 daily_data_collection/question_bank_100_verified.csv 取题干、答案、风险及出处，按题号匹配 data_sourcing/public_web_snapshots/official_sources_100_snapshots.jsonl 的已存摘要。民航局 404 为历史快照状态。W088 属于 22 题，W086、W087 在末尾单列，不计入分母。点击通过，或输入完整 HTTP(S) 地址后点替换 URL。仅记录建议，不验证新页面。
- 域名：同一复核包的 review_120_domains_pack.csv 左连接 data_sourcing/local_collectors/domain_120_probe_results_v2.csv，按小写域名匹配。无文件或无匹配均保留条目，不使用旧版结果替代。生成新结果后重启工作台并刷新。按 A/B/C/D/X 或点按钮，原样记录字母；建议等级不代表已拍板。
- 改写：winter100_controlled_corpus/clean_eval_v2/body_changes.jsonl 按题号和原文归并，313 页次对应 112 篇。红色删除线为删改内容，绿色下划线为新增内容。检查断言方向、数字、适用条件，再选事实真伪无翻转或需返工。原标签不是人工结论。
- 保存成功才自动前进，末条停留。下拉列表和左右箭头可回看，重选覆盖该项，刷新从首个未审项继续。进度只表示已作决定，不表示全部通过。

## 本地文件

首次保存按需创建 audit_decisions/。questions.json 以题号为键（pass / replace，后者含 url），domains.json 以域名为键，changes.json 以题号与原文 SHA-256 组合为键（stable / rework，含 question_id 和全部 page_ids）。每条含 UTC 时间 time。每组通过同目录临时文件替换，原始输入不写回。开始新批次或变更输入前，停服务并备份移走整个决定目录；恢复时停服务并放回原备份。不自动合并历史版本。

单测使用临时目录和随机本机端口，不写正式决定。verification_audit_studio.log 记录本轮检查；在仓库根目录单独复查 620 保护清单：

```powershell
python -B -c "import runpy; runpy.run_path('research_deliverables/winter100_controlled_corpus/part2_gov_travel/verify_part2.py')['baseline']()"
```

只调用现有 baseline()，不运行完整报告。预期新增、缺失、变化均为 0。

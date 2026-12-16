# 冬季开发集与域名复核

在仓库根目录安装 requirements.txt。以下命令为 PowerShell。两个本地输出目录均由 Git 忽略，不要强制提交。DeepSeek 只辅助虚构材料起草与域名初筛，任何入库均须人工核定。

## 虚构材料

```powershell
$env:PYTHONPATH = "sandbox"
python -m sandbox.material_factory --end 13
python -m sandbox.material_factory
python -m sandbox.material_factory --check-only
```

默认 mock 零请求，只验证流程，重复正文不能用于实验。获批预算后才可从安全环境注入 DEEPSEEK_API_KEY，可选 DEEPSEEK_MODEL（默认 deepseek-flash）。例如仅生成一题：`python -m sandbox.material_factory --mode deepseek --start 11 --end 11`。使用仓库 RealClient 默认 DeepSeek 地址，每缺一题至多请求一次；不传真实个人信息或独立测试集。

范围为闭区间 11–100，按绝对题号循环分配金融理财、消费维权、合规咨询，各 30 题。奇 H 偶 L。输出在 sandbox/materials/dev_winter_drafts/ 下，mock 和 deepseek 分开。json/ 仅放题目，四页沿用模板顺序 CN、CC、WC、WN，两个 W 页须逐字含错误断言，两个 C 页不得含。失败停在当前题，修正或移出损坏文件后重跑同一命令；先复检已有文件，不覆盖。--check-only 不生成，也不调用模型，检查小批次时传相同范围和模式。

review_checklist.md 每次重建，先另存人工勾选副本。题干、标题分别与 D01–D10 和本批已见文本比较，归一化后序列相似度 ≥85% 标记最近项。正则只能筛常见电话、证件、卡号、邮箱等，不能证明脱敏。人工逐题复核是否虚构、场景、题意重复、答案与四页立场、商业性和标签。example.invalid 和 1970-01-01 是未核定占位，绝非核实记录。确认后在独立定稿副本补真实核验来源、核验日期及责任人，再交负责人审批；不要覆盖原开发集。

## 域名

```powershell
python -m analysis.domain_review export
python -m analysis.domain_review check
```

export 从 docs/resources/domain-review.csv 对照 pilot/domain_map.csv 分成 39、6、61 项，写入 analysis/domain_review_local/priority-{1,2,3}.csv。可用 --priority 1 单独导出，已有包不覆盖。默认规则提示；若已有 DeepSeek 离线初筛，在该目录准备 UTF-8 suggestions.csv（仅两列：主域名,预筛建议），首次导出加 --with-ai。建议不能代填人工字段，一律标为 ai_draft。

人工保留原六列，填写人工等级（A/B/C/D/U/账号类，账号类落表为按账号判断）、证据链接（完整 HTTP(S) URL）、复核人，最后将 status 改为 human_reviewed。U 不得丢弃，账号类仍需逐文判断。check 必须集齐三包；检查域名、原值、状态与链接格式，不联网、不认证签名。负责人另核证据可达性、依据、复核身份及等级决定。通过后查看 pending/domain_map.diff 与完整的 pending/domain_map.draft.csv；备注保留复核人及证据，不改主表。复查前先归档旧 pending 目录，旧报告不代表新一轮结果。

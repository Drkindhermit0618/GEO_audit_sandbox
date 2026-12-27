# 寒假五人拆合表｜离线验收报告

分支 exp/winter100-dev，源提交 47f1b019468aa916e3ba074f4d6d15c25c095cef。Codex 本地实现与自测，Python 标准库及已有 openpyxl 3.1.5。无模型或采集请求，API 0、¥0.00，测试 socket 审计事件 0。未读取独立测试集；未提交或推送。自测不替代独立审查或正式开考授权。

## 保管员操作

在本工具目录运行，先把下列「私有目录」换成本机授权目录。拆表目录必须不存在。分发时只交个人文件，保管员留存两份清单。姓名编号按顺序对应第 1 至 5 段，两次拆分须使用相同顺序；可同时追加 --members 甲,乙,丙,丁,戊。默认 M1 至 M5。

### 拆表
```powershell
python -B collab_tool.py split-questions --template ../authoring_template_100.csv --out-dir "私有目录/发题"
python -B collab_tool.py split-citations --template ../platform_citations_kit/platform_citations_template.xlsx --out-dir "私有目录/发引用"
```

### 合表
每类回收目录只放对应的五份表，关掉 Excel。先对照清单核对人员和编号；合并按全局编号校验，不认证填表人。输出用新文件名，父目录须已存在。
```powershell
python -B collab_tool.py merge-questions --in-dir "私有目录/回收题" --out "私有目录/合并100.csv"
python -B collab_tool.py merge-citations --in-dir "私有目录/回收引用" --out "私有目录/合并2160.xlsx"
```

## 结果与口径

- 新增 14/14，verify_p1.py 33/33。既有测试经 runpy 原样执行，仅重定向临时目录到新工具包内。计划节点和预算是既有模拟输出，不是实付。合成记录、转换结果与回退副本随临时目录清理。
- 题号 W001–W100，按四域各 25 题、每段连续 5 题分配。比对全部字段与顺序、UTF-8 BOM，qa_check.py 默认阈值通过 100、复核 0、红牌 0。
- 引用明细表头：citation_id, platform, original_grade, url, domain, publisher_or_title, question, answer, page_evidence, capture_date, collector。豆包、DeepSeek、腾讯元宝、千问每人各 108 行，全组各 540；评级 A/B/C/D/U。编号 WINTER-平台代码-六位流水号，仅保证同批唯一。个人表和合表保留 A2 冻结、B2:B2161 与 C2:C2161 下拉及第二页七行说明。citations_to_frame.py 转出 2160 条 JSONL，按编号逐字段比对一致。
- 表头、题号缺重越界、四个固定列、引用编号缺重、平台、评级、行数和平台分布异常均被拦截；四种目标已存在均退出 2，原字节不变。引用合并同时沿用原转换器完整性检查。
- 保护基线：五目录 10+101+100+385+23=619，加协议 620/620 逐项 SHA-256 不变。父目录递归排除本工具包 51/51 不变，含引用及质检工具包。首次清单断言误将含额外 15 个脚本的 635 项清单当成 620 项，已改为核对指定子集并另比整个父目录。日志保留原失败与纠正记录。
- 在工具目录运行 python -B -X utf8 test_winter_collab.py 重测。python -B rollback.py 默认副本演练已验证移除 2/2，协议原件与副本前后同哈希、同字节。仅显式追加 --apply 才在分支和指纹验证后删除 collab_tool.py、test_winter_collab.py，保留其余四份。未执行实际删除。

逐项源指纹、命令、退出码、合并输出流、文件首行及字节数见同目录 winter_collab_verification.log。无待定验收项。

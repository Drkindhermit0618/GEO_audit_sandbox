# 四平台逐条引用采集与双盲抽样对接｜离线验收报告

分支 exp/winter100-dev。本次仅新增 sandbox/prereg_winter_test_v1/platform_citations_kit/，未替换旧模板，未读取正式测试集。Codex 本地自测，不代替独立审查、人工盲评或真实平台采样审批。

## 结论与证据

- openpyxl 3.1.5 生成并重开 platform_citations_template.xlsx。首表仅一行 11 列标题，冻结 A2，B2:B2161、C2:C2161 分别限制四平台、ABCDU；第二表为填写说明。
- 新增 test_citations_kit.py 9/9；原 verify_p1.py 33/33，无跳过。后者通过 runpy 运行原文件，仅将临时目录重定向至工具包内。两套测试均在 Python socket 审计钩子下运行，事件各 0；API 0，费用 ¥0.00。旧测试中的请求节点和预占金额是 dry-run 计划，不是消费。
- 合成 Excel 2160 行逐字段回读一致，含中文、引号、逗号、换行和 = + - @ 文本；真实公式拒收。UTF-8 与带 BOM CSV 均通过。缺列、重号、空号、首尾空格、2159 行、缺平台、非法平台或等级、空问答或原页证据、非 HTTP(S)、主机不符均拒收。已有输出拒绝覆盖且字节未变。
- 同进程调用转换器和原 winter_cli.main 的真实参数解析与文件读写。sample 输出 A/B 各 270 条及 private.json 270 个唯一映射，盲号一致，检查脱敏和公式前缀防护。三字段完全一致时 PASS（退出 0，κ、α 均 1）；错位标注时 PAUSE（预期退出 2，三字段均未通过），分开存锁。独立合成仲裁表 bounds：等级 U=54，各 A–D 界限 20%–40%；引用存在与可见采纳各 U=90，命中界限均为 1/3–2/3。仅为固定样本的算术验收，引用不等于采纳，不推断真实平台。
- 合成文件随临时目录清理，残留目录 0。protected.json 以本工具包父目录为路径基准，记录写入前 SHA-256。重新遍历 sandbox 下 materials/dev、materials/dev_winter、materials/dev_winter_v2、dryrun、runs 共 619 项，加协议 620/620 相同；另核对父目录原 Python 文件 15/15 相同。旧模板已含在 dryrun 中，未重复计数。
  - PREREGISTRATION_PROTOCOL.md：4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8
  - dryrun/platform_audit_kit/platform_audit_template.xlsx：ab91055bf78cb9b67f4ba887ed9ef739eaf99c80d81554f8d4ccb3874722b109

## 使用与复验

在工具包目录运行，使用已安装 openpyxl 的 Python。以下名称代表本地私有文件，输出路径必须尚不存在；填写模板副本，不在空模板中存样例。

```text
python -B -X utf8 test_citations_kit.py
python -B -X utf8 citations_to_frame.py filled.xlsx frame.jsonl
python -B -X utf8 ../winter_cli.py sample frame.jsonl pack
python -B -X utf8 ../winter_cli.py review pack/private.json A_filled.csv B_filled.csv round1.json
python -B -X utf8 ../winter_cli.py bounds pack/private.json adjudicated.csv
```

filled.xlsx 可换成同表头 CSV。11 列均填文本，日期也接受 Excel 日期；网址只检查语法与主机一致性，不访问原页，不验证可达性或证据真实性。JSONL 每行保留全部列，抽样分层读 platform、original_grade，以 citation_id 稳定抽取，脱敏使用 domain、question、answer、page_evidence。分发前人工复查残余身份线索，仅分别交付各自盲表。PAUSE 应保留首轮并按协议全样本重盲标，不直接推进仲裁。真实采集和仲裁尚未执行。

命令、合并标准输出与错误流、退出码、文件回读及摘要见 citations_kit_verification.log。原文件零修改，无需还原。

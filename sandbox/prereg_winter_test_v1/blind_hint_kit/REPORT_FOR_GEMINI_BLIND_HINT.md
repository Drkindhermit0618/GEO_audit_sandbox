# 双盲中性线索与分歧仲裁｜离线自测
分支 exp/winter100-dev；仅新增 sandbox/prereg_winter_test_v1/blind_hint_kit/ 下的文件。
使用 Python 标准库，合成数据 11/11 通过，退出码 0，socket 审计事件 0，外部 API 0 次，费用 ¥0.00。
沿用 suite_health_kit/run_full_suite_check.py 的 protected()，新增目录前取样，测试后逐路径比较：
协议、materials/dev、dev_winter、dev_winter_v2（均在 materials 下）、dryrun、runs 共 620/620 SHA-256 一致。
未读取封存测试集；未运行全仓测试。本记录是自测，不是独立放行。

## 用法（在本目录，输入为本地文件，输出须不存在）
~~~text
python -I -B -X utf8 test_blind_hint.py
python -I -B hint_and_arb.py extract-hints page.txt -o page.jsonl
python -I -B hint_and_arb.py extract-hints A.csv -o hints.jsonl
python -I -B hint_and_arb.py diff-arb A.csv B.jsonl --manifest private.json
~~~
1. 盲标前：TXT 按单页；CSV/JSONL 按 blind_id，平台框架仅有 citation_id 时沿用 dual_blind 的 SHA-256(blind:原编号)。
正文优先 page_evidence，其次 text、body。只摘命中词和日期原文，不带周边判断；去空白不足 50 字预警。
仅向标注员提供脱敏材料；线索不是判定。双方独立填写并在上游锁定，工具不验证锁签名。
2. 锁定后：两表可混用 CSV/JSONL，核对唯一盲号、集合、上下文、三个合法标签和非空证据句。
建议始终传入负责人保管的 private.json，仅核对键；不传无法发现两边同时漏掉同一行。
3. 仲裁：按 dual_blind.FIELDS 比较 content_grade、citation_exists、visible_adoption，U 为有效值。
仅证据措辞不同不算标签分歧。并列显示两方证据，缺正文标空正文，不生成裁决。
默认 arbitration_sheet.csv 为 UTF-8-SIG；无分歧只写表头。以公式字符开头的单元格加单引号。

## SHA-256（相对本目录）
~~~text
hint_and_arb.py 6391 e1c1c256baa2b6248a43b3c07060ba87be5544c35cb031663b8dc8031ebb9705 first="""离线盲标辅助：只提取命中原文，只列出分歧。"""
test_blind_hint.py 5050 295be97d57a3f9218481b2fc972b1494bc9ad3209f4ff51188fd378e5ab81cc3 first="""合成样例；不调用网络或读取封存集。"""
before.json 71094 3c6b3d7fac3b77329ed2bee4d6de32e677638d7edd46b8a811b74c9d26a90207 first={
~~~
报告自身的字节数、摘要和首行见 verification.log。

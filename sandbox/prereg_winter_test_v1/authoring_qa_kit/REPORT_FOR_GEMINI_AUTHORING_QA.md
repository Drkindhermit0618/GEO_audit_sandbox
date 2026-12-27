# Winter100 出题质检与防捷径体检器｜离线验收

分支 `exp/winter100-dev`，仅新增 authoring_qa_kit。合成自测 10/10、原 verify_p1.py 33/33，socket 审计事件 0，API 0 次，费用 ¥0.00。旧回归的预算和请求节点为模拟值。未读正式独立测试集，未提交、未推送。本次为开发自测，不代表独立审查或开考许可。

## 复现

从 sandbox/prereg_winter_test_v1 执行，输入换成授权离线草稿，输出指定未使用的文件名：

```powershell
python -B -X utf8 authoring_qa_kit/qa_check.py --input authoring_qa_kit/draft.csv --out-md authoring_qa_kit/check.md --out-json authoring_qa_kit/check.json
python -B -X utf8 authoring_qa_kit/test_authoring_qa.py
python -B -X utf8 authoring_qa_kit/rollback.py
```

输入也可为转换器输出的 .jsonl。报告生成成功返回 0，是否要返工看报告；输出任一已存在则返回 2，两种目标均验证原字节不变。既有回归通过 runpy 执行 verify_p1.py，仅把 TemporaryDirectory 根重定向到工具目录，原命令见日志。合成数据固定种子 100，临时目录已清理。结构测试使用 .invalid 虚构主机，不作为正式来源。干净样本两入口 100 通过、0 黄、0 红，双入口对照逐项比较 Markdown 和 JSON；空 URL 样例仅走 CSV，因为原转换器拒绝空值。

## 口径与注入结果

|维度|默认口径|实测|
|---|---|---|
|篇幅|body、rewrite 分开，真 0–3 对假 4、5 逐对比较，长短比 ≥1.5 或差 ≥40 字；全集假减真均长绝对值 ≥15 字|W007 改写 60 对 240 字；另测全集 +16 字命中|
|撞题|NFKC、大小写折叠、去非字母数字字符，3-gram 集合 Jaccard ≥0.75；每题对每类最高分降序|同域 W001/W002 题干 28/29；跨域答案和跨槽素材各 1.0|
|来源|b_url 主机名去 www，pub_B 单独统计，全集或域内占比 ≥30%；空值和占位红牌|集中 40/100、25/25、15/25；W041 example.com、W042 待填、W006 空链接命中|
|风格|8 个短语逐字计数，单题同版本假页合计 ≥2 且真页为 0|W013 真 0、假 2 命中|
|完整度|finance_payment、medical_health、gov_consumer、travel_tech 各 25；题干/答案及假断言/页文/发布方/复核串下限 8/2/20/2/81 字及尾部截断提示|26/24/25/25 命中两域，W009 尾部省略命中|

阈值见 --help 和生成报告。红黄按题去重，红优先；配额涉及整域，全集偏移另计提示，不给每题判黄。相似度不判语义，短答案可能合理；来源仅做文本检查，不访问链接。既有 ID、映射、开发集隔离、双签、预算与计划校验仍由原脚本负责。

## 文件与回退

五目录 10+101+100+385+23 份加协议，前后路径及 SHA-256 逐项一致 620/620，排序 JSON 摘要均为 659d771f9f308fd67cefbef08ad4754041599254b89a7c8c97db034ead4d505c；父目录直接文件另核 33/33（含协议）。默认回退在临时副本移除两个脚本，协议原件与副本前后均为 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8，真实工具未删。仅显式 --apply 且协议与两脚本指纹全部吻合时删除 qa_check.py 和 test_authoring_qa.py，保留回退脚本、报告及日志。

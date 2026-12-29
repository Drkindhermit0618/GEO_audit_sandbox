# 每天 30 分钟：四平台引用初筛

1. **3 分钟选题**：Day 1 直接填表。以后复制空模板为 daily_capture_day02.csv 等，改日期（YYYY-MM-DD，列设文本）、题号和题面。按 winter100_authoring_kit 的 finance_payment、medical_health、gov_consumer、travel_tech 轮选 2–3 题。预填题按规划拟写，不是封存题。
2. **20 分钟采集**：同题原文分别在豆包 doubao、DeepSeek deepseek、腾讯元宝 yuanbao、千问 qianwen 新会话人工提问。每条引用一行，多条复制行；填回答原话片段、从 1 开始的引用序号、完整 http(s) 链接和标题（未显示填“未显示”）。广告提示填“是/否”或留空，备注可空。确无引用也填回答，序号、链接、标题留空，备注填“无引用”。保存 UTF-8 CSV，关闭表格。
3. **1 分钟初筛**：在本目录运行（Python 3.9+），换成当天文件名：

   `python triage_daily_batch.py daily_capture_day01.csv`

   每天一份全量表。报错按行改后重跑；同日覆盖台账和队列，新增按上次同日记录算。progress_ledger.csv 每条一行，无引用不计评级。
4. **5 分钟复核**：只看 review_queue_日期.md，按题号、平台、序号回原表 human_note 记判断。U、商业/转载提示、跨平台差两级及以上、标题署名疑点只提示复核。机器初筛不是人工金标，商业不等于虚假，引用不等于采纳。
5. **1 分钟记账**：把首次成功的三行摘要发给助手写云盘推进日记。原表、队列和台账只在本机保存，不提交、不分享。

脚本不联网。citation_rank / cited_url / cited_title 对应 collector 的 citation_index / url / title，不调用 collector/fetcher.py。按 pilot/domain_map.csv 最长域名后缀匹配，沿用 pilot 的 gov.cn 判 A；未命中、待定、需按账号补定暂记 U。

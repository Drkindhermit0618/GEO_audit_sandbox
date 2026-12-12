# 四平台采集 → 负责人收件箱

只录入人工采集或获准 API 已返回的回答和公开引用。工具不登录、不自动操作四个平台。

## Windows 成员

1. 负责人先在仓库根目录运行一次 `python -m pip install -r requirements.txt`。双击 `collector/collect.cmd` 生成 `collector/local/input.xlsx`；已存在则直接续采。
2. 在“采集”页按下拉框填写。每份回答一行，前七列必填；成员和账号用代号；题号 F-K01 / F-R120 等，界面网页或 App，腾讯元宝归一为元宝。链接按显示顺序 Alt+Enter 换行，无引用留空。不要录入密钥、私密链接或真实客户资料。
3. 保存并关闭 Excel，再双击。检查 `local/batch/统计.json` 中八个「平台/轮次」计数、失败及待补定项；寒假计划每平台 240 题 × 2 轮，合计 1920 份回答（不是实际进度）。失败行保留在表中；修正后重跑同一批。请勿同时开两个任务。
4. 仅把本次生成的 `记录.xlsx` 改为唯一文件名如 `记录_A_R1.xlsx` 后交到 `data/pilot/inbox/`。不含 test、测试、练习。负责人运行 `python -m analysis.pilot inbox` 后再 `python -m analysis.pilot merge`。计划与题单只有模板表头，不会伪造计划覆盖率。请另存实际事前计划。
5. 每个批次独立保存整个 local 目录；换批次前将它改名并移至仓库外妥善保管。勿提交原始输入、台账或数据库。若校验不通过，旧文件仍在，不应当作新导出。

## 命令行（仓库根目录）

```sh
python -m collector.batch --template collector/local/input.xlsx
python -m collector.batch --input collector/local/input.xlsx --out collector/local/batch --retries 2 --interval 1
```

也接受 UTF-8 JSONL（每行一个回答，不能用扁平快照台账代替）：

```json
{"round_label":"R1","member":"A","account_id":"DB01","platform":"豆包","interface":"网页","question_id":"F-K01","answer_text":"示意回答","citations":[{"url":"https://example.org/","title":"示意标题"}]}
```

- 先整批校验，编号相同且内容相同的回答折叠，冲突则拒绝。重复引用不删除。仅同批同轮完全一致的 URL 复用抓取；`duplicate_citations` 按 pilot 规范化 URL 另计，不合并证据。每次抓取单独提交 SQLite，重启跳过成功项；临时失败指数退避，重试耗尽或永久失败时退出 2，保留行和异常，不以空内容充成功。
- 逐跳公网上限 5 跳，按主机限速，固定已核验地址并验证 TLS；不使用系统代理。完整 200 响应体上限 2 MiB，仅记录摘要、时间、原链接、落地链接和完整 SHA-256，不保存正文。HTTP 字符集 → meta → UTF-8 → GB18030。按原引用链接查 218 条表，与 pilot 一致；待定和按账号判断需人工补定。
- 旧版 `python -m collector` 只抓扁平链接，`python -m collector.bridge` 只转换已有结构化回答，不替代批处理。Python 低层两表交换接口在入库时须显式使用 `for_merge=True`。导出前复读检查四表、模板表头和收件箱识别，单文件原子替换。

统计文件中 coverage 是回答行数，distinct_questions 是去重题数，repeated_observations 为额外观测数，missing_from_union 以本批题号并集列差异。matched_240 仅表示八格拥有相同的 240 个不同题号，不能证明题号与事前冻结题单相符或证明实采。分成员交表时局部批次不满 240 题是正常的。未提供的模型与模式显示为「未记录」。

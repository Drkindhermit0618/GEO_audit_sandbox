# collector — 合规引用页快照采集脚手架

本模块用于衔接 **官方带搜索 API / 人工录屏采集** 与 `analysis/pilot/` 六步审计流水线：
- **只读合规抓取**：仅对公开可访问引用链接执行标准 `GET`（含 SSRF 内网地址阻断、同域名礼貌限速、2 MB 响应上限），严禁自动操作或对抗注入商业 AI 搜索界面；
- **可复现留痕**：使用纯 Python 标准库提取 `<title>` 与正文纯文本摘要，并记录原始字节流的 `SHA-256` 哈希；
- **原子导出**：同时输出标准 `JSONL` 快照台账与对齐 `pilot/GEO预实验记录模板.xlsx` 字段的 `CSV`。

## 快速使用

```bash
python3 -m collector \
  --input data/pilot/inbox/citations_raw.jsonl \
  --out-jsonl data/pilot/out/snapshots.jsonl \
  --out-csv data/pilot/out/citations_for_pilot.csv \
  --interval 1.0
```

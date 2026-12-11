# collector — 合规引用页快照采集与收件箱桥接模块

本模块用于衔接 **官方带搜索 API / 人工录屏采集** 与 `analysis/pilot/` 六步审计流水线：
- **只读合规抓取（`collector/fetcher.py`）**：仅对公开可访问引用链接执行标准 `GET`（含 DNS 内网解析校验、IPv4 映射 IPv6 拦截、最多 5 跳逐跳 SSRF 重定向校验、同域名礼貌限速、2 MB 响应上限），严禁自动操作或对抗注入商业 AI 搜索界面；
- **稳健解码与可复现留痕**：支持 `HTTP Content-Type → <meta charset> → UTF-8 → GB18030` 中文网页解码，使用纯 Python 标准库提取 `<title>` 与纯文本摘要，并记录原始字节流 `SHA-256` 哈希；
- **收件箱一键桥接（`collector/bridge.py`）**：将结构化回答与引用 JSONL 直接原子导出为与 `pilot/GEO预实验记录模板.xlsx` 表头一致的 `.xlsx` 记录表，自动调用 `pilot/domain_map.csv`（218 条域控表）填充主机名/主域名/注册域名/域名级（自动），放入 `data/pilot/inbox/` 后可被 `analysis/pilot/inbox.py` 原生识别为 `记录表`。

## 快速使用

```bash
# 1. 抓取公开引用页快照并输出 JSONL + CSV
python3 -m collector \
  --input data/pilot/inbox/citations_raw.jsonl \
  --out-jsonl data/pilot/out/snapshots.jsonl \
  --out-csv data/pilot/out/citations_for_pilot.csv \
  --interval 1.0

# 2. 将结构化四平台回答与引用 JSONL 桥接导出为 analysis/pilot 记录表 .xlsx
python3 -m collector.bridge \
  --input data/pilot/inbox/answers_raw.jsonl \
  --output data/pilot/inbox/记录_R1_四平台.xlsx
```

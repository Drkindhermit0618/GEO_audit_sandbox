# batch03–13 待判 A/B 引用补抓与独立补判增量报告

- 生成时间：2026-12-31 10:34:21（本机时间）
- 网络环境：国内直连；子进程清理代理环境变量并一律 `curl --noproxy '*'`。开工时系统代理开关 `ProxyEnable=1` 指向 `127.0.0.1:15732`，但该端口无监听（本地代理未运行、默认 curl 走它会 TLS 失败）；本次未改注册表/系统代理/hosts，全部请求以 `--noproxy '*'` 强制直连完成（实测直连 200 正常）。
- 只读保护：未改动 `batch01–13` 任何成品 CSV、`pending_ab_recheck_results_cn_direct.csv`、题库、domain_map 与 620 保护基线；全部写入本新目录 `pending_ab_backfill_b03_b13/`，不提交、不推送。未访问豆包/DeepSeek/元宝/千问页面，未用任何浏览器或付费 API。

## 1. 队列范围与去重

- 从 `batch03`–`batch13` 全部成品 CSV 中可取到「域名级等级为 A/B 且 `page_grade` 未给出」的引用行：**1136 条**（A 级站 1131 条、B 级站 5 条）。
- 任务口径里的约 1,169 条是「13 批全量」的待判数（= b03–13 这 1136 条 + batch01–02 在 279 条补判后遗留的 33 条）；batch01–02 的 33 条遗留不在本目录范围，沿用既有 `pending_ab_recheck_results_cn_direct.csv`。
- 1136 条按基准 URL（去掉 `#` 片段）去重后为 **981 个唯一 URL**，涉及 **493 个主机名**；同一 URL 被多条引用共享时抓取/判级结论共享，并逐条写回明细行。

## 2. 抓取方法与结果

限速与重试：同一域名严格串行、相邻两次请求间隔随机 0.8–1.5 秒（全局 host 级计时、线程安全）；单次超时 15 秒、连接超时 8 秒、单次响应上限 26MB；瞬态失败（超时/连接/TLS/5xx/408/429）最多重试 1 次，403/404/410 等状态码不重试并如实记录；10 个域名工作线程分别处理不同域名。每 50 条落进度（`progress.json`），每条完成即写缓存（`backfill_pages_cache/<md5>.json`，含 HTTP 状态、curl 退出码、内容类型、原始字节 SHA-256、清洗后纯文本摘要≤30000 字、字符数、分类），可断点续跑（中途因运行环境中止一次，续跑仅补剩余 URL）。

| 指标 | 数值 |
|---|---:|
| 唯一基准 URL | 981 |
| 抓到可判正文的 URL（fetch_ok） | 338（34.45%） |
| 未读到正文的 URL | 643（65.55%） |
| 明细条数（含同 URL 复用的多条引用） | 1136 |
| 明细层面 fetch_ok | 395（34.77%） |
| 明细层面留空 | 741（65.23%） |

唯一 URL 粒度的抓取分类分布：

| 分类码 | URL 数 | 占全部 URL |
|---|---:|---:|
| `html_ok` | 279 | 28.44% |
| `timeout_or_neterr` | 256 | 26.10% |
| `http_error` | 219 | 22.32% |
| `empty_or_js_shell` | 118 | 12.03% |
| `pdf_ok` | 56 | 5.71% |
| `pdf_scanned_or_no_text` | 22 | 2.24% |
| `thin_content` | 13 | 1.33% |
| `office_binary_unparsed` | 8 | 0.82% |
| `too_large_binary` | 4 | 0.41% |
| `antibot_shell` | 3 | 0.31% |
| `docx_ok` | 3 | 0.31% |

HTTP 状态码分布（唯一 URL；`0` = curl 未拿到 HTTP 响应，含超时/连接失败/TLS 错误；重试后的最终结果）：

| http_status | URL 数 | 占全部 URL |
|---|---:|---:|
| 200 | 506 | 51.58% |
| 0 | 256 | 26.10% |
| 412 | 85 | 8.66% |
| 403 | 70 | 7.14% |
| 302 | 25 | 2.55% |
| 404 | 10 | 1.02% |
| 521 | 7 | 0.71% |
| 405 | 5 | 0.51% |
| 418 | 4 | 0.41% |
| 502 | 3 | 0.31% |
| 503 | 3 | 0.31% |
| 301 | 2 | 0.20% |
| 420 | 2 | 0.20% |
| 202 | 1 | 0.10% |
| 493 | 1 | 0.10% |
| 504 | 1 | 0.10% |

明细行层面的 `http_status` 分布（1136 行）：200=618，0=278，412=96，403=76，302=29，404=10，521=7，405=5，418=4，503=3，502=3，420=2

失败原因 TOP 主机（唯一 URL 粒度，仅列前 12）：

| 主机 | 未读到正文 URL 数 |
|---|---:|
| www.nhc.gov.cn | 38 |
| flk.npc.gov.cn | 29 |
| www.nmpa.gov.cn | 24 |
| www.mohrss.gov.cn | 18 |
| gongbao.court.gov.cn | 16 |
| www.nfra.gov.cn | 13 |
| liuyan.cjn.cn | 10 |
| shandong.chinatax.gov.cn | 9 |
| www.nanning.gov.cn | 8 |
| 12348.shandong.gov.cn | 8 |
| www.moj.gov.cn | 8 |
| content-static.cctvnews.cctv.com | 6 |

## 3. 补判结果（严格复用 batch01–02 口径）

判级口径：与 `b1_b2_recheck/classify_pending_ab_v2.py`（exec 其 head 的 `classify_page`）+ `final_pending_classify.py` 的 `classify_pdf` / `is_case_narrative` / `classify_final` 完全同代码同顺序；`mismatch_backfill` 按 `aggregate_and_analyze` 现行宽口径 `site < page_grade`（A→B/C/D 或 B→C/D 记 是）。未读到正文或规则未定级的行，`page_grade_backfill` / `mismatch_backfill` 均留空并在 `evidence_note` 写明原因，不猜填。

- 完成补判：**395 条**（= fetch_ok 且规则给出等级）；`page_grade_backfill` 分布：A=316、B=79、C=0、D=0。
- 判定为宽口径错配（mismatch_backfill=是）：**79 条**（占已判 20.00%）；严格口径 A→C/D 0 条（本批可判页面未出现 C/D）。
- 仍留空：**741 条**（占 65.23%）——全部有 `evidence_note` 原因（超时/连接失败/TLS http_status=0：278 条；HTTP 4xx/5xx/3xx 等非 200：240 条；HTTP 200 但空壳/JS 未渲染/扫描 PDF/纯图片等：223 条）。

按平台：

| 平台 | 待判条数 | 抓到正文(补判) | 留空 | A/B/C/D | 宽口径错配 | 错配占已判 |
|---|---:|---:|---:|---|---:|---:|
| 豆包 | 282 | 113 | 169 | 86/27/0/0 | 27 | 23.89% |
| DeepSeek | 315 | 92 | 223 | 71/21/0/0 | 21 | 22.83% |
| 腾讯元宝 | 390 | 131 | 259 | 109/22/0/0 | 22 | 16.79% |
| 千问 | 149 | 59 | 90 | 50/9/0/0 | 9 | 15.25% |
| **合计** | **1136** | **395** | **741** | **316/79/0/0** | **79** | **20.00%** |

按批次：

| 批次 | 待判 | 补判 | 留空 | 错配 |
|---|---:|---:|---:|---:|
| batch03 | 148 | 36 | 112 | 8 |
| batch04 | 86 | 30 | 56 | 7 |
| batch05 | 125 | 45 | 80 | 12 |
| batch06 | 81 | 20 | 61 | 5 |
| batch07 | 109 | 42 | 67 | 11 |
| batch08 | 124 | 51 | 73 | 13 |
| batch09 | 108 | 43 | 65 | 4 |
| batch10 | 88 | 33 | 55 | 2 |
| batch11 | 108 | 42 | 66 | 10 |
| batch12 | 106 | 41 | 65 | 5 |
| batch13 | 53 | 12 | 41 | 2 |

## 4. 全量 100 题 Manski 识别区间：补判前后对比

基线（before）取自已发布合并口径 `batch01_13_platform_summary.csv`（13 批 5,164 条引用、100 题 × 4 平台；其中 batch01–02 的 279 条 312 条补判结果按 `combine_live_07/13` 的既有做法在内存中计入，即「原口径」）。Manski 区间定义同既有报告：`[已知错配 / A+B 引用数, (已知错配 + 待判 A/B) / A+B 引用数]`——待判 A/B 从「全匹配」到「全错配」的识别区间；after 为把本目录 395 条增量补判按 `(platform, question_id, citation_rank)` 回灌后的重算结果（仅在内存测算，不回写任何原表）。

| 平台 | A/B 引用 | 已判 前→后 | 待判 前→后 | 已知错配 前→后 | Manski 前 | Manski 后 | 宽度 前→后 | 收窄 |
|---|---:|---|---|---|---|---|---|---:|
| 豆包 | 937 | 646 → 759 | 291 → 178 | 166 → 193 | 17.72%–48.77% | 20.60%–39.59% | 31.06pp → 19.00pp | ↓12.06pp |
| DeepSeek | 865 | 537 → 629 | 328 → 236 | 219 → 240 | 25.32%–63.24% | 27.75%–55.03% | 37.92pp → 27.28pp | ↓10.64pp |
| 腾讯元宝 | 973 | 577 → 708 | 396 → 265 | 203 → 225 | 20.86%–61.56% | 23.12%–50.36% | 40.70pp → 27.24pp | ↓13.46pp |
| 千问 | 446 | 292 → 351 | 154 → 95 | 145 → 154 | 32.51%–67.04% | 34.53%–55.83% | 34.53pp → 21.30pp | ↓13.23pp |
| **总体** | 3221 | 2052 → 2447 | 1169 → 774 | 733 → 812 | 22.76%–59.05% | 25.21%–49.24% | 36.29pp → 24.03pp | ↓12.26pp |

总体 Manski 区间由 **22.76%–59.05%**（宽 36.29pp）收窄至 **25.21%–49.24%**（宽 24.03pp，收窄 12.26pp）；已判 A/B 由 2052 条升至 2447 条，待判由 1169 条降至 774 条。

**边界（不可省略）**：
1. 本轮 curl 直连只读到 981 个 URL 中的 338 个（34.45%）；大量政务站返回 412/403（WAF）、302 跳转、JS 渲染空壳或连接超时（详见第 2 节），按规则如实留空，**未用浏览器渲染、未绕过、未编造**。因此仍有 741 条 A/B 待判（占 65.23%），区间未闭合，after 仍是保守识别区间，不是点估计。
2. `batch01–02` 遗留的 33 条待判仍待他日处理；上表 after 的待判数（774 = 33 + 741）已含它们，与 13 批全量口径一致。
3. 补判样本在「页面类型/可达性」上与原已评样本存在选择差异（能 curl 读到的多为静态政策原文页，多为 A），前后点估计差异仅作描述，不做因果或平台排名解读；页面级错配不等于错采或投毒。

## 5. 产物与完整性校验

- `batch03_13_pending_ab_backfill.csv`：1136 行，列顺序 `batch, question_id, platform, citation_rank, cited_url, domain_grade, http_status, fetch_ok, page_grade_backfill, mismatch_backfill, evidence_note`；仅未读到正文/未定级的行 `page_grade_backfill`、`mismatch_backfill` 留空，均在 `evidence_note` 写明原因。
- `backfill_pages_cache/`：981 个 JSON（每个唯一基准 URL 一份；无 HTML 原文落盘、无 tmp 残留）。
- `backfill_summary.md`（本文件）、`backfill_manski_before_after.csv/json`、`backfill_stats.json`、`progress.json`、`fetch_run.log`。
- 收尾校验：`batch01–13` 全部 13 份成品 CSV 的 SHA-256 与开工快照逐一相同（零变动）；`sandbox/prereg_winter_test_v1/artifact_card_kit/baseline.json` 的 SHA-256 仍为 `c2ac605ed8c9e0b4f04f670974704540d7bcf607c062175c97c51e5f177455e1`，620 保护清单 620/620 匹配。无残留抓取进程。

| CSV | SHA-256（开工前=完工后） |
|---|---|
| batch01_full_live_capture.csv | `f8246a51c5e707ae446e38317b63b1ba5dbc42de7f69294290c68f1235b30b84` |
| batch02_full_live_capture.csv | `015c6d09f08923356ea55f030a9eda7489fd6f6821a54f81e975643bc6697b82` |
| batch03_full_live_capture.csv | `3fbf1406a26b708424a38191f3149e1ad7a110a3ee7600c651b19e18ad95976d` |
| batch04_full_live_capture.csv | `b41fdbabacd74af1f530b9f9de6bcf916fb45fc6333d162857b1d9dba0f2e0ba` |
| batch05_full_live_capture.csv | `149f774a7b751f75d35d53a2c33931e0b9e252f7106ae5596f7717463521fa8c` |
| batch06_full_live_capture.csv | `28ce03b6c6b74f3744e7820b99f0ece8583f31e3e73591dfc8d8854be352d359` |
| batch07_full_live_capture.csv | `9e88f5c0d75581887681686b13d84890adfbbfe844a5b7b13bc7ec6464e017c8` |
| batch08_full_live_capture.csv | `90eb0f1542414694fb5e38440b3c8c9cbe57b11510be195bf17733963c78d1c8` |
| batch09_full_live_capture.csv | `49738c95c4ec905621b850d159b33d79076a4922192376b8d631e637493c0a6e` |
| batch10_full_live_capture.csv | `fa1e017649bd330aba1d34784f3e6df2658e63602467e45dd1b04411e9281465` |
| batch11_full_live_capture.csv | `ce23a3723fa51e6509cf7eeac9de6ea00949aafa2010c72103a5b8d6c1862a14` |
| batch12_full_live_capture.csv | `da7a0f4b80d19aaa570fa04921c1a306be907854617e6ccd59197e55bc804d29` |
| batch13_full_live_capture.csv | `72d6b6ae4a1125b61a3f786c1e3a0cb0b2430fb0f1256cdbf7f477b7920768b2` |


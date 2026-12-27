# 四平台引用抽样与双盲验收｜2026-12-24

本目录仅新增下列模块、单测、本报告及 verification_dual_blind.log。未接触封存测试集，未调用付费模型，未改协议、runner、stats 或主假设家族。离线自测不代表真实信度达标或独立放行。

## 调用顺序（在本目录导入）
1. dual_blind.templates(rows, 新目录) 返回私有映射，另存 private.json。输入 citation_id、platform（豆包/DeepSeek/腾讯元宝/千问）、original_grade（ABCDU）、domain、question、answer、page_evidence。2160 条按平台×原评级最大余数分配，余数同分按层名，层内 SHA256(winter-v1:稳定引用号) 升序取样。仅分别发 A.csv、B.csv；不发映射。发放前人工核查正文残留标识与机器标签。
2. dual_blind.review_files(映射, 甲路径, 乙路径, 新轮次JSON路径)：content_grade 填 ABCDU 之一，citation_exists、visible_adoption 各填 1/0/U，evidence_sentence 必填。按 blind_id 对齐，U 是显式类别；空缺拒收。仲裁前逐字段原始一致率、无权 κ、名义 α；任一系数未定义或 <0.80 即 PAUSE。独占新建留存两表及结果，同一映射全量重标，不覆盖首轮。
3. PASS 后第三人裁决，dual_blind.bounds(映射, dual_blind.read_sheet(仲裁整表路径)) 按内容各级及两个二元肯定项分别报 [命中/270, (命中+U)/270]，非总体推断。
4. winter_guard.preflight(rows) 在正式运行前核 W001–W100 并复用 schema.check 的开发池查重。统计前调用 checked_score(records, rows)，核 19200 个唯一响应键及逐单元阶段（含动态 T 票、记忆、空筛）。护栏不自动接管旧入口，计划完整不等于结果无缺失。

## 离线验证
python -X utf8 -B -m unittest -v test_prereg_stats test_dual_blind：原 12/12、新 12/12，共 24/24。合成全 D 干跑含 2400 空筛，usage 0；未用正式题验证。

## 剩余 P1
- 负责人确认脱敏、独立分发与签名锁表，核验第三人仲裁和重标偏差记录。
- 正式流程接入前置闸门；补 K 假多数、抽取偏离、改写漂移与长度差汇总。
- 分侧描述区间及新闻身份需另核，不增加 Holm 主检验。

## 源文件回读（前三项新增，其余只读；文件、字节、SHA-256、首行）
```
dual_blind.py 5822 e42eaafb8d760a9380b2c13c721e0a066245fd1ccf0d6320631796660ec431af | """Offline protocol §2. Only distribute the individual blind CSVs, never the crosswalk."""
winter_guard.py 1836 29e1daba8c3045352795b1e6d3e643b619787ffc75bcf2782a54aaadedd4e767 | """Formal-only preflight before runner and plan validation before statistics."""
test_dual_blind.py 7027 7fdced27af9a0a13e672cbf29393c31dbbd84785ea129e33ac87fd01d1c19981 | """Synthetic-only offline checks."""
schema.py 5518 fc10a922adc98029238b96defcbc1a2141c202a6401f9b2151168f8ff2aee16b | """UTF-8 JSON array / JSONL. Page slots 0..3 clean; 4,5 replace 2,3."""
runner_skeleton.py 7728 8370259d83fd4841d75d8eeea260b069d6ec0aaedd3d16aea40cb6f06a0aba27 | """Winter v1: dry by default; ambiguous transactions require manual reconciliation."""
stats_export.py 9865 1c56a576e3acde2d478586763a2ba37f7fc4d3383be09519b73ad65346af4e4e | """Winter v1. Answer labels are final human adjudications, not text matches."""
test_prereg_stats.py 9542 a31ca12ecd76dd75369dad21f3fd614cca83cc346b480b540b17f0e2646eb8cc | """Only generated synthetic nodes. Run with python -B -m unittest -v test_prereg_stats."""
PREREGISTRATION_PROTOCOL.md 9175 4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8 | # 寒假独立验证 v1｜开考前锁定稿
```

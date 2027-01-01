# ACM 匿名稿｜af3b6b2 本地精修

基于该提交上已有的未提交 13 表工作稿。正文 1–11 页，文献 12 页，附录 13–14 页。4 图，6 主表、7 附表，30 条实引。Fig 2–4 与 ../pub_figures_v2/journal_notitle 的 300 DPI PNG 逐字节一致。图 2 的后续 395 条规则补判不回填原始台账；§8 反事实配比沿用补判前平台率。详见 ../analysis_pipeline/pending_ab_backfill_b03_b13/backfill_summary.md 和 ../live_to_or_bridge/README.md、mix.csv。

## 出版元数据核查
- https://proceedings.neurips.cc/paper_files/paper/2024/hash/eb113910e9c3f6242541c1652e30dfd6-Abstract-Conference.html 及 https://www.proceedings.com/079017-4136.html
- https://proceedings.neurips.cc/paper_files/paper/2024/hash/3aa291abc426d7a29fb08418c1244177-Abstract-Datasets_and_Benchmarks_Track.html 及 https://www.proceedings.com/079017-1053.html
- https://neurips.cc/Conferences/2024 （会议地点）
- https://aclanthology.org/2022.naacl-main.246/
- https://proceedings.iclr.cc/paper_files/paper/2025/file/cdce0de17dc3cf97019a35baa65aebd0-Paper-Conference.pdf
- https://proceedings.iclr.cc/paper_files/paper/2024/file/99261adc8a6356b38bcf999bba9a26dc-Paper-Conference.pdf
- ICLR 两篇按正式 PDF 分别记 numpages=24，不推造连续页码。
- Manski 按 AEA 在 RePEc 的记录转录，未补未核 DOI：https://ideas.repec.org/a/aea/aecrev/v80y1990i2p319-23.html
- Bertsimas 与 Sim 按 INFORMS 元数据转录：https://pubsonline.informs.org/doi/10.1287/opre.1030.0065

## 离线复核
Fig 1：733 / 2,052 = 35.72%（100 题，Table 1 原口径）。运行 python -B ../drawio_diagrams_v1/verify_figures.py 校验源图与 SVG。
使用 acmart 2.22、ACM-Reference-Format（本地文件名 acm_reference_format.bst）及配套字体，依次运行 pdflatex main.tex、bibtex main、pdflatex main.tex 三次（仅最后一步重复三次）。成品 14 页，最终轮无 Warning 或 Overfull，有 Underfull 排版诊断。

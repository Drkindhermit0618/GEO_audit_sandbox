# 一手材料的离线副本（11/6 下载）

- 用途：Claude 11/6 核对整合修订稿时打开过的原始入口，下载存档，供 Codex 在不联网时核对（`docs/codex-tasks.md` 任务 6）。仅供核对，不对外发布。
- 以原始网址为准；网页之后可能更新。

| 文件 | 原始网址 | 支撑正文的哪些说法 |
|---|---|---|
| `T-CAPT_026-2026_news.cn版_406af.pdf` | https://www.news.cn/digital/20260812/3323a47bda40437f8a42ee135670ab2f/406af459871640348d0d31faf6945267.pdf | 2.2、2.3、5.2：第 1 章、3.8、4.6、6.2、6.3（表 1 及注 1–5，印刷页第 9–10 页）、9.2。参考文献引用的是这一份 |
| `T-CAPT_026-2026_xinhuanet版_06aa6.pdf` | https://www.xinhuanet.com/digital/20260812/3323a47bda40437f8a42ee135670ab2f/06aa68dd8bff40ecbd2295cb41cd3020.pdf | 同上。8/24 生成，条文与上一份相同，起草单位和起草人名单有增补 |
| `Google_评分指南_2025-09-11_第6_9_22页.pdf` | https://static.googleusercontent.com/media/guidelines.raterhub.com/en//searchqualityevaluatorguidelines.pdf | 2.2：§0.1（第 6 页）单次评分不直接决定排序；§1.0（第 9 页）对单个页面评级；§3.3（第 22 页）网站和内容创作者的声誉按页面主题调查。从 182 页全文（SHA-256 `46aa9ea1fd004a09d68ececd7acdb18ec505061f52598fa69a856dfea94a6a06`）中截取这三页 |
| `Google_2024-03-05_spam政策博文.html`、`.txt` | https://blog.google/products-and-platforms/products/search/google-search-update-march-2024/ | 2.2：“Site reputation abuse”一节 |
| `网信办_2025版稿源单位名单有关情况说明.html`、`.txt` | https://www.cac.gov.cn/2025-08/14/c_1756886951645965.htm | 2.2、8.1：名单只列单位主体；转载新闻信息应当转载稿源单位发布的新闻信息 |
| `新京报_罗亦丹_2026-03-16.html`、`.txt` | https://m.bjnews.com.cn/detail/1773639970168869.html | 2.1：据央视 3·15 曝光转述，十余篇智能手环软文发布两小时后被某大模型抓取照搬 |
| `LiuQ_arXiv2610.11932v1_首页.pdf` | https://arxiv.org/pdf/2610.11932v1 | 11.1：NDSS 2027 和 DOI 写在论文首页，arXiv 页面没有。从全文（SHA-256 `9108bf486c3afcb8a7e0001be007412f614715e57a105c1ef9b5a9075d605296`）截取首页 |
| `arxiv_元数据_35篇.xml` | https://export.arxiv.org/api/query （35 个编号） | 11.1：35 篇预印本的题目、作者、版本和 arXiv 注明的接收情况 |
| `crossref/*.json` | https://api.crossref.org/works/ 加 DOI | 11.1：本次新增 10 篇期刊论文的卷期页码 |

- `.txt` 是从网页抽出的正文，去掉了脚本和样式。
- 六篇近邻论文（04 号材料里的分母和条件）没有存全文：联网时打开 arXiv 核对；不联网时以 04 为准，并在审查结果里注明。

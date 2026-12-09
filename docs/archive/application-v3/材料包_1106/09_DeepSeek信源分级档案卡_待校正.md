# 生成式搜索中的信源分级：六项机构文档档案卡

**检索与核验日期：** 2026-11-04  
**证据规则：** 只记录已实际打开并读取的文档；引文逐字摘录，仅合并 PDF 换行，页码为文档印刷页码；官方宣称的机制与第三方实测/批评分开标注；无法确认的链接写“链接待核”，未读到的写“未获取到原文”。为支撑具体论断，部分卡片在 2–4 段核心引文之外附有补充引文；所有引文均逐字摘录，补充引文不改变原文含义。

**关于 Q1/Q2/Q3 的说明：** 本轮对话未给出三问的正式定义。为完成映射，以下按项目核心关切暂定：**Q1＝站点/域名级整体定级的规则与失效；Q2＝单页内容质量判定的规则与失效；Q3＝生成式搜索中的信源可信度防御与治理设计。** 若研究框架的编号不同，只需替换标签，卡片内容不受影响。

## 完成情况

| 项 | 状态 | 说明 |
|---|---|---|
| 1 Google 评分员指南 | 完成 | 已下载官方 PDF 全文（182 页），逐节核对 |
| 2 Wikipedia Perennial Sources | 完成 | 已取当前修订版与学术研究；页面修订时间 2026-10-28 |
| 3 NewsGuard | 完成 | 已取官方方法页、评分说明与争议报道 |
| 4 T/CAPT 026—2026 | 部分完成 | 标准正文已获取；**《编制说明》未获取到原文**，卡在哪里见该卡 |
| 5 网信办稿源单位名单 | 完成 | 已取 2025 版说明、名单入口与《互联网新闻信息服务管理规定》 |
| 6 其他实践（MBFC / Credibility Coalition / ClaimReview / Trust Project） | 完成 | 四项均取官方页面或同行评议论文 |

**第二轮增补：** Google 2024 年 site reputation abuse / scaled content abuse 政策原文与 QRG “Buy Xanax” 例；Wikipedia ADL 裁决案例与 Wikimedia Foundation 声明；NewsGuard 的 NewsBreak 争议与 Nieman Lab 早期批评；CAC 2021 版准入条件、1,358 家与 2025 版 1,459 家的对比；T/CAPT 立项时间线与 6.3 条款意图分析；Trust Project 的机器可读信号。

---

## 一、Google Search Quality Rater Guidelines

**【文档名】** *General Guidelines*（Search Quality Rater Guidelines，搜索质量评估员指南）  
**发布机构：** Google LLC  
**版本 / 生效日期：** 2025-09-11 版（封面标注 “September 11, 2025”；截至检索日，官方 PDF 仍为该版）  
**获取链接：** https://static.googleusercontent.com/media/guidelines.raterhub.com/en//searchqualityevaluatorguidelines.pdf  
**文档类型：** 指南（评分员培训文本，不是排名算法规范）

**核心机制：**

1. **评级单位是“页面”，不是域名。** 评级员对每个页面做 Page Quality（PQ）整体判断，使用 Highest / High / Medium / Low / Lowest 五级滑尺，并允许 Lowest+、Low+、Medium+、High+ 四个半级。它不是打分表，没有数值阈值，依赖评级员的整体判断。
2. **判定顺序是“目的—危害—其余”。** 先判断页面真实目的；若目的有害或设计来欺骗用户，直接判 Lowest。再判断是否造成指南所列危害；若有害、不可信或 spammy，也判 Lowest。只有通过这两道筛查，才进入 MC 质量、声誉、E-E-A-T 等常规考量。
3. **Lowest 的触发条件是多条“一票否决”式规则**，包括：页面被黑/篡改/灌水、MC 无意义、MC 几乎无努力/原创/价值、标题极端误导/耸动/夸张、广告或 SC 故意遮挡 MC、YMYL 页面完全缺少责任主体信息、声誉极差、E-E-A-T 极低等。
4. **“误导性标题”横跨两档。** 在 4.5.3 “Deceptive Design” 下，标题与内容无关可构成 Lowest；在 5.2 “Low Quality Main Content” 下，夸张、耸动但尚未达到欺骗程度的标题构成 Low。指南明确把标题视为 MC 的一部分。
5. **YMYL 是主题属性，不是站点标签。** YMYL 包括 Health or Safety、Financial Security、Government/Civics & Society、Other 四类；指南强调 YMYL 是光谱，分为 clear YMYL、may be YMYL、not/unlikely YMYL，清晰 YMYL 页面要求最高的准确性与专家共识一致性。
6. **MC 质量按四个维度判断：** effort、originality、talent or skill、accuracy；信息类页面看事实准确，YMYL 页面看与“well-established expert consensus”的一致性。没有可计算的分数或权重。
7. **站点声誉是页面评级的输入，但要求按主题核查。** 指南要求对所有 PQ 任务做声誉调查；同一网站可能在幽默视频上可信、在金融信息上不可信。也就是说，域名级先验存在，但被要求“按主题、按内容类型”使用。

**可直接引用的原文片段：**

> “Lowest quality pages are untrustworthy, deceptive, harmful to people or society, or have other highly undesirable characteristics. The considerations for Lowest quality include quality of the MC, reputation, E-E-A-T, etc., but there are special checks you will need to complete first.”（第 29 页，§4.0）

> “The page title is extremely misleading, shocking, or exaggerated.”（第 30 页，§4.0 的 Lowest 评估表，“The title of the page”一行）

> “All pages or websites using deception of any type should be rated Lowest because they are Untrustworthy.”（第 36 页，§4.5.3）

> “Pages with a misleading title or a title that has nothing to do with the content on the page. People who come to the page expecting content related to the title will feel tricked or deceived.”（第 37 页，§4.5.3 “Deceptive design”）

> “The title of the page is also considered part of the MC. Titles are important because they represent the page in search results and help users decide what to click on. A misleading title can lead to a poor search experience. Exaggerated or shocking titles are evidence of Low quality because of the poor user experience that results when users see the actual MC after reaching the page.”（第 60 页，§5.2）

> “Some topics have a high risk of harm because content about these topics could significantly impact the health, financial stability, or safety of people, or the welfare or well-being of society. We call these topics “Your Money or Your Life” or YMYL.”（第 11 页，§2.3）

> “Because YMYL assessment is a spectrum, it may be helpful to think of topics as clear YMYL, definitely not YMYL or something in between.”（第 11 页，§2.3）

> “The quality of the Main Content (MC) is one of the most important considerations for PQ rating. The MC plays a major role in determining how well a page achieves its purpose.”（第 21 页，§3.2）

> “This specific page has been created or modified on this organization's website in hopes that people will click on the link to buy the prescription drug Xanax. This is a spam technique. Spammers hope that the page will rank well in search results because the website is otherwise high quality.”（第 52 页，§4.7 “Lowest: Buy Xanax” 例）

> “You may also use the in-between ratings of Lowest+, Low+, Medium+, and High+. Please interpret the “+” as “+ ½,” meaning that the Lowest+ rating is halfway between Lowest and Low, Low+ is halfway between Low and Medium, etc.”（第 19 页，§3.0）

> “Important: Low quality MC does not meet the standard for Lowest and is not harmful, but it is unsatisfying for the purpose of the page or causes the page to fail to achieve its purpose well.”（第 61 页，§5.2）

**已知的批评或失效案例：**

- **官方自我限定：** 指南自己承认“deceptive page types”无法穷举：“No list of deceptive page types will be complete—deceptive websites continue to evolve as people and search engines figure out how they are being tricked.”（第 36 页）这等于承认规则天然滞后于操纵手法。
- **指南不是排名算法：** Google 公开说明，评分员的评分“are not used directly in our ranking algorithms”，只作为聚合数据用于评估系统表现（Google, 2020, *How Google delivers reliable information in Search*, https://blog.google/products-and-platforms/products/search/how-google-delivers-reliable-information-search/）。Google 2026 年文档也明确：“While E-E-A-T itself isn't a specific ranking factor.”（https://developers.google.com/search/docs/fundamentals/creating-helpful-content） 因此不能把 QRG 的等级直接当作排序权重或“可信度分数”。
- **Google 自己把“域名声誉”与“页面质量”的分离写成政策。** 2024-03-05 的政策说明称：“Sometimes, websites that have their own great content may also host low-quality content provided by third parties with the goal of capitalizing on the hosting site's strong reputation.” 同日强化的 “scaled content abuse” 政策把 “producing content at scale to boost search ranking — whether automation, humans or a combination are involved” 纳入 spam。Google 2025 年文章进一步称其为 “a pay-to-play scheme designed to fool our ranking systems and users”，并称 “A site can’t pay or use deceptive measures to improve its ranking in Search.” 这说明域名级声誉信号会被套利，不能自动传递到该域名下的每个页面；页面级批量生成则对应另一种失效。（https://blog.google/products-and-platforms/products/search/google-search-update-march-2024/；https://blog.google/inside-google/company-announcements/defending-search-users-from-parasite-seo-spam/）
- **判定依赖人工滑尺：** 五级加半级的序数判断、无统一数值阈值，意味着同一页面在不同评级员之间可能存在差异；指南用大量示例校准，但没有可复现的量化规则。

**与本项目的关系：**

主要对应 **Q2**，同时为 **Q1** 提供对照。它证明页面级判定是一套“目的—危害—MC—声誉—E-E-A-T”的序数判断，而不是可计算的内容质量分数；同时，站点声誉仍是页面评级的必要输入，说明“域名级先验”并未被放弃，而是被要求按主题和内容类型使用。可用于论证：**单页规则无法单独承担生成式答案的信源防御，而域名级声誉又会被寄生内容套利。** QRG 第 52 页的 “Buy Xanax” 例就是典型：页面挂在 U.S. Green Building Council 这类高质量站点上，仍因页面内容被判 Lowest；这说明页面级判断能抓住域名级声誉漏掉的套利，但也说明它依赖逐页审核，难以规模化。

**可写入申报书的表述（150 字以内）：**

> Google《搜索质量评估员指南》（2025-09-11）以单页为评级单位，按页面目的、危害性、主要内容质量、站点声誉与 E-E-A-T 作五级整体判断；欺骗性目的、误导性标题可直接判为 Lowest，YMYL 主题则提高准确性与专家共识门槛。该文件是评分员培训指南，不是排名算法规范。

---

## 二、Wikipedia “Perennial Sources” 清单及其形成机制

**【文档名】** Wikipedia:Reliable sources/Perennial sources（WP:RSP）  
**发布机构：** 英文维基百科编辑社群（Wikimedia Foundation 提供平台，但不拥有内容裁决权）  
**版本 / 生效日期：** 当前修订版 revid 1382387523，修订时间 2026-10-28；页面明确“consensus can change”  
**获取链接：** https://en.wikipedia.org/wiki/Wikipedia:Reliable_sources/Perennial_sources  
机制说明（Wikimedia Foundation, 2024-06-26）：https://wikimediafoundation.org/news/2024/06/26/wikimedia-foundation-statement-volunteer-processes-reliable-sources/  
**文档类型：** 社群维护的共识索引（非政策、非指南）

**核心机制：**

1. **清单性质：** 它不是“可靠源总表”，而是“被反复讨论过的来源”的讨论摘要。页面自述为 “a non-exhaustive list of sources whose reliability and use on Wikipedia are frequently discussed”，并强调“it is not a general or comprehensive list of all generally reliable or unreliable sources in the world”。
2. **入榜门槛：** 需要一次不中断的 RfC，或至少两次在可靠来源布告板（RSN）上的实质性讨论；RSN 讨论中来源名在章节标题时至少 2 名合格参与者，其他讨论至少 3 名；合格参与者须至少就来源可靠性发表过一次评论。
3. **分级标签：** 主要有五类：Generally reliable（在其专业领域内一般可靠）、No consensus / marginally reliable（无共识、视语境而定）、Generally unreliable（一般不可靠）、Deprecated（社群经 RfC 正式废弃）、Blacklisted（因链接灌水等被技术性列入黑名单）。另有 Request for comment、Stale discussions、Discussion in progress 等过程标记。
4. **例外标注：** 不是简单的“域名好/坏”。以《华尔街日报》为例，条目写“generally reliable for news”，但博客按 WP:NEWSBLOG 评估、评论按 WP:RSOPINION 处理。更细的例子是 Washington Free Beacon：2012–2018 年（Matthew Continetti 任编辑）判为 generally unreliable，2019 年至今（Eliana Johnson 任编辑）判为 generally reliable，并提示其讽刺/幽默文章与特定作者文章需单独处理。也就是说，例外可以按**内容子类、时间段、编辑任期、作者**标注。
5. **争议裁决：** 在 RSN 或 RfC 中由编辑讨论，关闭时的结论文本对后续具有权威性；但“Consensus can change”，新证据或新论证可以重启讨论。若某来源四年以上未再讨论，页面标记为 “Stale discussions”，提示共识可能已变化。2024 年的 ADL 案例是这一机制的公开样本：120 余名志愿者在 3 场讨论中辩论，最后由 3 名未参与讨论的志愿者组成的 panel 关闭；结论是 ADL 在以色列/巴勒斯坦冲突之外仍为 generally reliable，反犹主义主题可引用但附例外。基金会明确表示不干预该决定。
6. **不是自动执行的政策：** 页面明确说它不是 policy or guideline，也不是“pre-approved sources”或“banned sources”清单；它只是讨论索引，具体条目仍要回到链接的讨论。

**可直接引用的原文片段：**

> “This is a non-exhaustive list of sources whose reliability and use on Wikipedia are frequently discussed. This list summarizes prior consensus and consolidates links to the most in-depth and recent discussions from the reliable sources noticeboard and elsewhere on Wikipedia.”（导言）

> “For a source to be added to this list, editors generally expect an uninterrupted request for comment on the source's reliability, or two or more significant discussions about the source's reliability in the past that took place on the reliable sources noticeboard. For a discussion to be considered significant, most editors expect no fewer than two qualifying participants for RSN discussions where the source's name is in the section heading, and no fewer than three qualifying participants for all other discussions. Qualifying participants are editors who make at least one comment on the source's reliability.”（§Inclusion criteria）

> “Context matters tremendously, and a source's reliability depends on the claim for which it is being used. When in doubt, defer to the linked discussions for more detailed information on a particular source and its use. Consensus can change, and if more recent discussions considering new evidence or arguments reach a different consensus, this list should be updated to reflect those changes.”（导言）

> “Most editors consider The Wall Street Journal generally reliable for news. Use WP:NEWSBLOG to evaluate the newspaper's blogs, including Washington Wire. Use WP:RSOPINION for opinion pieces.”（WSJ 条目，2025 年最后讨论）

> “Most editors considered the Washington Free Beacon to be generally unreliable as a source during the editorship of Matthew Continetti, particularly for material about BLPs or political topics. There was no consensus to deprecate it in a 2020 discussion, and a 2025 discussion confirmed consensus for its status as generally unreliable.”（Washington Free Beacon 2012–2018 条目）

> “Most editors considered the Washington Free Beacon to have become generally reliable during the editorship of Eliana Johnson. However, some editors consider it a partisan source. All editors should be aware that the Free Beacon sometimes publishes satirical or humorous articles which should be distinguished from their usual journalistic work. Some editors found articles by Andrew Stiles (The Stiles Section) generally unreliable.”（Washington Free Beacon 2019–present 条目）

> “Hundreds of sources are listed on the list of perennial sources, and thousands more have been discussed on the reliable sources noticeboard without being listed.”（Wikimedia Foundation 声明，2024-06-26）

> “The ADL discussion was closed by a panel of three volunteer contributors who had not participated in the discussion beforehand. The role of an RfC closer is to weigh the arguments presented based on their quality and logical soundness, regardless of who presented them, and determine whether a consensus was reached; they do not directly decide the issue, only judge the outcome of the discussion.”（Wikimedia Foundation 声明，FAQ）

> “The Foundation has not, and does not, intervene in decisions made by the community about the classification of a source.”（Wikimedia Foundation 声明，2024-06-26）

**已知的批评或失效案例（学界评价与实证）：**

- **覆盖稀疏、非强制：** 2025 年论文 *What did Elon change? A comprehensive analysis of Grokipedia* 直接指出：“This list is not comprehensive—it includes only 880 domains—and it is not strictly enforced. Inclusion in the “generally unreliable” (or even “blacklisted”) source category doesn't mean a domain is in practice never cited on Wikipedia, but it is discouraged.”（§3.4.1；https://arxiv.org/abs/2511.09685）
- **域名级、跨语言不一致：** 2025 年论文 *Language-Agnostic Modeling of Source Reliability on Wikipedia* 指出，只有少数语言版本有类似清单；“sources flagged as unreliable in one language edition are often still used in others, highlighting the variability in how source reliability is perceived across cultural and linguistic contexts.” 这直接说明域名级定级是社群/语言情境依赖的，不是普适事实判断。（https://arxiv.org/abs/2410.18803）
- **规模有限且分类计数可查：** 同上论文统计英文清单（2023-03-30）为 blacklisted 569、deprecated 125、generally unreliable 178、no consensus 137、generally reliable 184，合计 1,193 个域名条目；相对于全网信源，覆盖极窄。
- **正面实证：** *Longitudinal Assessment of Reference Quality on Wikipedia*（WWW 2023）以该清单操作化“非权威引用”，发现 “The RR score has remained below 1% over the years as a result of the efforts of the community to eliminate unreliable references.” 这说明清单机制在英文维基内部确实产生了可观测的引用治理效果。（https://arxiv.org/abs/2303.05227）
- **共识滞后：** 页面自身用 “Stale discussions”（四年未讨论）提示共识可能过时；这既是透明性设计，也是更新滞后的自认。

**与本项目的关系：**

对应 **Q1**。它是“域名/站点级共识定级”的最完整公开样本：有入榜门槛、有五类标签、有子类/时段/作者级例外、有 RfC 裁决与“共识可变”机制。可用于论证域名级定级的三个结构性失效点：**覆盖稀疏、粒度粗、跨语言/跨社群不一致**；同时其“例外标注”说明纯域名黑白名单在实践中必须降级为“带条件的域名先验”。ADL 案例进一步说明，RSP 的裁决是社群程序而非平台算法：争议来源可以按主题拆分为“一般可靠 + 主题例外”，而基金会明确不介入；这对本项目回答 Q1 的“谁定级、谁裁决、谁救济”具有直接参照意义。

**可写入申报书的表述（150 字以内）：**

> Perennial Sources 清单以域名/站点为单位，汇总可靠来源布告板与 RfC 的共识，分 generally reliable、no consensus、generally unreliable、deprecated、blacklisted 五类，并以内容子类、时段、编辑任期标注例外；它是索引，非政策。

---

## 三、NewsGuard 的评级方法说明

**【文档名】** *Website Rating Process and Criteria*（网站评级流程与标准）  
**发布机构：** NewsGuard Technologies, Inc.  
**版本 / 生效日期：** 方法页标注 “Last updated April 14, 2026”；评分说明页另行解释红/绿到分数的展示变更  
**获取链接：** https://www.newsguardtech.com/ratings/rating-process-criteria/ ；评分展示说明：https://www.newsguardtech.com/note-to-users/  
**文档类型：** 方法说明（商业评级产品）

**核心机制：**

1. **对象是“站点”（news and information websites），不是单页、不是单条 claim。** 由记者与编辑团队人工评估，产出 0–100 分和 “Nutrition Label”（逐项解释、证据、出版商回应、评级历史）。
2. **九项标准、固定权重、通过/不通过：** 22 分“不发布虚假或严重误导内容”；18 分“负责任地采集与呈现信息”；12.5 分“有效纠错”；12.5 分“正确处理新闻与评论的区分”；10 分“避免欺骗性标题”；7.5 分“清晰标注广告”；7.5 分“披露所有权与资金来源”；5 分“披露谁负责，包括利益冲突”；5 分“提供内容创作者姓名及联系/履历信息”。合计 100 分。
3. **非线性计分：** 每项是 pass-fail，要么拿满该项分值，要么零分；某些不适用项可记 “N/A”，此时出版商仍获得该项分值。NewsGuard 自己承认这会让分数“less precise”，但认为对人类评分数千站点更可行。
4. **分数到标签：** 100＝High Credibility；75–99＝Generally Credible；60–74＝Credible with Exceptions；40–59＝Proceed with Caution；0–39＝Proceed with Maximum Caution。历史上 **60 分及以上为 Green，60 分以下为 Red**；后来改为直接显示具体分数，理由是否定红绿二值化“fails to communicate the relative scores”。
5. **程序性保障：** 分析师起草 Nutrition Label；若可能判失败，先联系网站所有者征求评论；至少一名高级编辑与两位联合 CEO 复核；定期更新；出版商可提交正式投诉并公开链接。
6. **例外类别：** Satire（讽刺站）与 Platform（以用户发布为主、缺乏审核的平台）不按九项标准打分，只给描述性标签。

**可直接引用的原文片段：**

> “Based on our analysts’ judgment of a site’s performance on these nine apolitical criteria, which are each weighted differently with the points for all adding up to 100, each site is assigned a 0-100 score, also expressed as 0% to 100%, and a rating level indicating the degree to which, in NewsGuard’s judgment, it adheres to the weighted criteria.”（方法页导言）

> “All criteria are pass-fail, meaning that a site either receives all of the points associated with the criterion or receives no points for that criterion. In some instances, this may make the scores less precise, but the alternative of giving sites some but not all of the relevant points is not feasible for a process that involves human beings rating thousands of news sites.”（方法页，§Rating Criteria）

> “In some specific cases described below, a site can receive an “N/A” for a criterion that NewsGuard determines does not apply to the website, in which case the publisher receives the points associated with that criterion.”（方法页，§Rating Criteria）

> “Until now the Red has been used as a shorthand way to denote scores below 60 out of 100 possible points, based on adherence to the nine weighted criteria; a score of 60 or above received a Green.”（评分展示说明页）

> “The disadvantage of this binary display, however, is that it fails to communicate the relative scores that sites receive.”（评分展示说明页）

**已知的批评或失效案例：**

- **二值化被官方自己否定：** NewsGuard 在 *Note to Users* 中承认 “The simple Red-Green approach did not capture the nuance in our scoring of sites.” 这不是外部批评，而是评级方对自身产品失真的公开承认。
- **MailOnline 2019 年争议（有承认与改判）：** BBC 2019-01-23 报道，Daily Mail 方面称 NewsGuard 的警告是 “this egregiously erroneous classification”，正与 NewsGuard 交涉；Press Gazette 2019-01-31 报道称 NewsGuard 随后改变了对 MailOnline 的判定，称 “We were wrong”，新表述为 “generally maintains basic standards of accuracy and accountability”。这是一个评级方公开承认误判并上调的案例。（BBC：https://www.bbc.com/news/technology-46976834；Press Gazette：https://pressgazette.co.uk/news/we-were-wrong-us-news-rating-tool-boosts-mail-online-trust-ranking-after-talks-with-unnamed-daily-mail-exec/）
- **Consortium News 2023–2025 年诉讼（粒度争议）：** Courthouse News 2025-03-26 报道，NewsGuard 给 Consortium News 47.5 分；原告称 NewsGuard 只审阅了 5 篇文章，却给全站 20,000 多篇文章/视频贴上“false content / 不合格”的站点级标签，索赔 1,360 万美元。NewsGuard 以 Nutrition Label 属于受第一修正案保护的编辑意见为抗辩；纽约南区联邦法院以原告未能证明“actual malice”驳回诉讼。**注意：** 这是原告主张与法院程序性裁决，不等于法院认定评级内容失实；但它把“站点级标签覆盖全站”的粒度问题公开化。（https://www.courthousenews.com/judge-throws-out-libel-suit-against-media-misinformation-rating-firm-newsguard/）
- **NewsBreak 2024 年争议（样本代表性问题）：** NewsGuard 2024-01 给 NewsBreak 12.5/100；NewsBreak 总法律顾问 2024-04-29 公开回应称，该评级主要基于 2023-01 与一名前员工的电话，且用 3 篇过期文章 + 1 段视频代表其每日 10 万+ 内容；NewsGuard 编辑回应 “We believe all of these issues are addressed in the Nutrition Label.” 这是“站点级评级以少量样本代表全站”的又一公开争议（出版商主张，非法院裁决）。（https://www.newsguardtech.com/feedback/publisher/newsbreak-com/）
- **二值化标签的早期批评：** 2018 年 Joshua Benton 在 Nieman Lab/CJR 评论称，NewsGuard “trying to attack a real problem in misinformation; they’re doing interesting work that I enjoyed exploring. But the upside of this sort of labeling — a quick way to make a judgment at a glance — is in direct tension with the nuance modern media literacy requires.” 这是对“一眼判断”的早期批评，与 NewsGuard 后来放弃红绿二值化的自述相呼应。（Nieman Lab, 2018-08-24；转引自 Wikipedia NewsGuard 条目）
- **政治偏向指控（未定案）：** 据英文维基百科 NewsGuard 条目转引 Axios 2024-06-14 报道，2024 年美国众议院监督委员会对 NewsGuard 展开调查，指控其存在反保守派偏向；NewsGuard 否认，并称其标准是“apolitical”。该争议属于政治/监管争议，不是已证实的误判。
- **评分波动：** 同一站点会因标准执行、所有权/融资披露、新闻/评论区分等变化而被上调或下调；这说明 0–100 分是时间点快照，而非稳定属性。

**与本项目的关系：**

对应 **Q1**。它提供了最完整的“站点级 0–100 评级”样本：九维权重、pass-fail、N/A 计满分、60 分红线、人工复核与申诉机制。可用于论证：**站点级评级在商业上可规模化，但会把“单篇/单条 claim”的差异压平；二值化红绿尤其会制造“整站可信/不可信”的错觉**。Consortium 案是“全站标签 vs 少量样本”的现成证据。

**可写入申报书的表述（150 字以内）：**

> NewsGuard 以九项新闻实务标准按 22/18/12.5/12.5/10/7.5/7.5/5/5 权重加总为 0–100 分，60 分以上原以绿色标示、以下以红色标示；各项为通过/不通过，不适用项按 N/A 计满分。评级以站点为单位、由记者人工判定并定期复核。

---

## 四、T/CAPT 026—2026 团体标准

**【文档名】** 《生成式引擎优化（GEO）可信信息传播与信息生态治理规范》（T/CAPT 026—2026）  
**发布机构：** 中国新闻技术工作者联合会（CAPT）  
**版本 / 生效日期：** 标准封面：2026-08-11 发布，2026-08-12 实施。全国团体标准信息平台元数据另标“公布日期 2026-08-25、发布日期 2026-08-12”，与封面及新华网发布稿（8 月 11 日发布）存在不一致，引用时以标准封面为准并加注说明。  
**获取链接：** https://www.ttbz.org.cn/standardDetail/8617629717344255b65b44426dc77ce8.html  
标准全文 PDF（新华网）：http://www.xinhuanet.com/digital/20260812/3323a47bda40437f8a42ee135670ab2f/06aa68dd8bff40ecbd2295cb41cd3020.pdf  
官方发布稿：http://www.xinhuanet.com/digital/20260812/3323a47bda40437f8a42ee135670ab2f/c.html  
**文档类型：** 团体标准（规范性文件）

**核心机制：**

1. **适用对象：** GEO 服务提供方、使用方、第三方评估机构、行业组织、大模型平台方、AI 搜索引擎、内容平台、独立第三方检索源、智能体知识库运营方；覆盖受理、内容审核、语料接入、优化实施、传播控制、监测追溯、风险处置、高风险场景、组织能力（L1–L3）。
2. **第 6.3 条“来源可信度分级”：** 按合法性、权威性、真实性、稳定性、可核验性，把来源分为 A、B、C、D 四级：
   - A：政府部门、司法机关、监管机构等法定主体在职责范围内发布的信息；强制披露平台、官方统计数据；**纳入国家网信部门《互联网新闻信息稿源单位名单》的单位依法发布的原创新闻信息**；符合本文件要求并纳入 **GEO 可信媒体名单** 的媒体单位原创新闻；生效裁判文书/仲裁裁决；依法开放的档案、权威史志、国家权威数据库。使用规则：“可作为核心事实性引用的优先来源，仍应完成单条事实核验”。
   - B：同行评议论文、独立科研报告、行业协会白皮书、主流媒体原创报道、公安机关警情通报等动态性/过程性执法信息、权威科普平台、专业数据服务机构。规则：“可作为重要证据来源，必要时结合 A 级来源或多源交叉核验”。
   - C：企业官网、产品手册、商业报告、用户反馈、普通媒体报道、公开网页。规则：“可作为辅助来源，涉及核心事实主张时应提高核验强度”。
   - D：匿名来源、无法追溯来源、低质聚合站、历史违规来源、明显利益冲突且无法验证来源。规则：“原则上不应用于核心事实主张；确需使用的，应说明理由并加强复核”。
3. **关键的“双层结构”：** 6.3 只给“源级先验”；6.2 要求每条“核心事实主张”绑定九项证据要素：来源等级、来源名称、原始链接/原始文件、采集时间、最近核验时间、审核责任人、有效期、版本号、证据文件编号。也就是说，**源级 A 不等于该源每条话都真**，必须回到 claim 级证据。
4. **标准自己写明这一限制：** 表 1 注 1：“来源等级反映信息源整体可信程度，不当然等同于该来源发布的每一条具体信息均为事实。司法文书中的当事人陈述、媒体报道中的转述内容、专家观点、用户评价和预测性判断，应结合具体事实主张单独核验。”注 5 进一步规定：稿源单位名单/GEO 可信媒体名单中的原创新闻可按 A 级，但“新闻转载、转述、评论、预测性内容或非新闻信息，不当然按 A 级使用”；且“GEO 可信媒体名单未发布前，相关媒体来源仍按照表 1 其他规则判定”。
5. **动态复核：** “服务提供方应建立来源等级动态复核机制。来源发生撤销、处罚、重大更正、权威性变化或被发现存在虚假信息风险的，应及时降级、限制使用或重新核验。”
6. **GEO 可信媒体名单的性质：** 可由相关机构建立并动态调整，以稿源单位名单为基础范围，可纳入其他媒体；但标准明确它“不当然免除单条事实核验，不构成行政许可、官方认证、平台背书或排他性资格”。
7. **配套治理：** 7.1 要求事实库、观点库、营销表达库“三区分治”；8.3 把效果指标分为内部风控、过程履约、效果观察、AI 引用、生态观察五类，禁止“保证第一/稳定前三/必然被引用”等承诺；8.4 规定高风险事件 1 小时内初步响应、4 小时内初步止损。

**可直接引用的原文片段：**

> “服务提供方应根据信息来源的合法性、权威性、真实性、稳定性和可核验性，对来源进行A、B、C、D四级管理，见表1。”（第 6.3 条，第 9 页）

> “来源等级反映信息源整体可信程度，不当然等同于该来源发布的每一条具体信息均为事实。司法文书中的当事人陈述、媒体报道中的转述内容、专家观点、用户评价和预测性判断，应结合具体事实主张单独核验。”（表 1 注 1，第 10 页）

> “纳入《互联网新闻信息稿源单位名单》的单位，以及符合本文件来源管理要求并纳入GEO可信媒体名单的媒体单位依法发布的原创新闻信息，可按A级使用，仍应完成单条事实核验。新闻转载、转述、评论、预测性内容或非新闻信息，不当然按A级使用。GEO可信媒体名单未发布前，相关媒体来源仍按照表1其他规则判定。”（表 1 注 5，第 10 页）

> “内容发布、语料接入或入库前，应对核心事实主张完成证据要素绑定。每条核心事实主张至少应绑定：a) 来源等级；b) 来源名称；c) 原始链接或原始文件；d) 采集时间；e) 最近核验时间；f) 审核责任人；g) 有效期；h) 版本号；i) 证据文件编号。”（第 6.2 条，第 9 页）

> “该名单用于GEO服务中的来源管理、语料接入和项目适配参考，不当然免除单条事实核验，不构成行政许可、官方认证、平台背书或排他性资格。”（第 6.3 条，第 10 页）

**《编制说明》：未获取到原文（卡在哪里）**

- 全国团体标准信息平台该标准详情页的 `files` 字段为空，页面只提供标准正文预览（`hasCnPdf: true`），**未挂载《编制说明》附件**。
- 检索范围：平台详情页 + 协会官网 2026-04-14 立项公告、2026-04-16 立项新闻、2026-08-11 发布公告 + 协会“新闻技联动态”分类页第 1–10 页；均未见该标准的征求意见函或《编制说明》附件。
- 中国新闻技术工作者联合会官网可检索到立项、发布公告与发布稿，但**未检索到该标准的公开征求意见函及其《编制说明》附件**；该协会其他标准的征求意见函公开列出了《编制说明》附件（如 2022 年《中文新闻信息结构化标注规范》），说明该协会具备此惯例，但 T/CAPT 026 的对应文件未公开。
- 因此，本卡**不把任何“编制说明内容”当作原文引用**。下面关于制定背景、条款意图与意见分歧的内容，均来自新华网 2026-08-12 官方发布稿，属于“官方发布稿所述”，不是《编制说明》原文。若申报书必须引用《编制说明》，需向归口单位（中国新闻技联新闻信息标准化分会）索取，或等待平台补充附件。

**制定背景与条款意图（据官方发布稿，不是编制说明原文）：**

**制定时间线（公开可核）：** 2026-04-14 立项公告（capt.cn/xhdt/3070.html）；2026-04-16 立项新闻（capt.cn/xhdt/3071.html）；2026-08-09 专家审查会；2026-08-11 发布；2026-08-12 实施。

- 起草规模：前言列出 39 家起草单位；新华网报道称“30 余家权威科研与产业机构共同参与编制”，涵盖央媒、高校、技术企业与媒体集团。主要起草单位包括新华网、媒体融合生产技术与系统国家重点实验室、新华社技术局、复旦大学马克思主义研究院、北京邮电大学网络安全学院、上海交通大学智能传播研究院、中国传媒大学数据智能与网络安全研究院、香港中文大学（深圳）智能决策实验室等。
- 意见规模：新华网报道“累计收到书面意见169条及多领域专家意见40余条，编制组逐条研究反馈”。
- 公开渠道未见征求意见函；从“169 条书面意见 + 40 余条专家意见”的规模看，意见征集更可能是定向/内部征集，而不是公开征求意见。不能把“审查会意见”等同于“征求意见阶段全部争议”。
- 条款意图（据新华网对主要起草人杨溟的转述）：“本标准的独特价值在于将治理重心从‘优化行为’前移至‘信息源头’，不是在出口处拦截，而是在源头处把关，帮行业确立什么样的信息值得被相信、被引用。” 这与 6.3 的“源级分级 + 6.2 主张级证据绑定”结构一致。
- 公开报道可见的审查会意见（**不是征求意见阶段全部争议**）：
  - 中国政法大学阴卫芝教授建议“进一步优化‘诚信真实’‘公平竞争’等基本原则的措辞，并将气象、地震、卫生防疫等法定官方发布渠道单独纳入最高等级信源管理，细化司法相关信源的分级标准。”这直接指向 6.3 的 A 级边界。
  - 田书和建议把原“高风险事件 4 小时初步止损”的时效进一步压缩，以匹配短视频时代传播节奏。
  - 刘鹏提出大模型输出有随机性，应优先保障全链路监测、统一统计口径与完整证据链交付，采用“过程履约监控 + 业务指标约定”的双重验收。
- **6.3 的条款意图（分析，不是编制说明原文）：** 用源级 A–D 降低逐条审核成本，用 6.2 的九要素证据绑定防止“源级信任”被滥用；但 A 级同时挂靠《稿源单位名单》和一个尚未发布的“GEO 可信媒体名单”，且注 5 明确转载/评论/预测不当然按 A 级。这意味着 A 级不是“单位级 blanket”，而是“单位 + 内容类型 + 单条核验”的组合。
- **不能据此断言“征求意见阶段存在已记录的争议”**：公开渠道只见到审查会意见与意见数量，未见逐条意见及编制组回应。这个空白本身就是需要标注的证据缺口。

**已知的批评或失效案例（文本自身与实施层面）：**

- **标准太新，尚无独立实证。** 2026-08 才发布，检索日未见第三方合规数据、行业测评或学术评估；不能把“标准规定了”当作“标准有效”。
- **关键配套名单尚未发布。** 6.3 的 A 级依赖《互联网新闻信息稿源单位名单》与“GEO 可信媒体名单”；注 5 明确后者“未发布前”按其他规则判定。也就是说，标准设计中的一个核心白名单仍是空的。
- **“GEO 可信媒体名单”的治理风险。** 标准说它可由“相关机构”建立并动态调整，且不构成行政许可/官方认证；但由谁建立、依据什么程序、如何申诉、如何避免变成商业背书，标准正文未给出可操作程序。这是一个实施层面的制度缺口（分析，不是已证实的失效）。
- **元数据不一致。** 标准封面、ttbz 平台、SPC 页面分别出现 8-11、8-12、8-25 三个日期口径；引用时必须注明来源，否则会被质疑版本不清。
- **条款边界仍靠人工。** A 级中的“法定职责范围内”“依法发布”“原创新闻”都需要逐条判断；6.3 注 5 也承认转载/评论/预测不当然按 A 级。标准没有给出自动判定算法，实际执行仍依赖审核员。

**与本项目的关系：**

对应 **Q1 + Q2 + Q3**，是本项目最直接的可比制度。它没有停留在“域名级黑白名单”，而是把 **源级 A–D 先验**与 **claim 级九要素证据绑定**拼成双层结构；同时用 7.1 三区分治、8.3 指标分类、8.4 熔断与纠偏，把“生成式搜索中的商业可见度操纵”纳入过程治理。其注 1 是“源级分级不等于主张真实”的规范表述，可直接支撑本项目关于“域名级定级失效”的论断；其注 5 与“GEO 可信媒体名单未发布”则暴露了白名单依赖的落地难题。

**可写入申报书的表述（150 字以内）：**

> T/CAPT 026—2026 第 6.3 条将来源分为 A/B/C/D 四级，A 级涵盖法定机关、稿源单位名单及 GEO 可信媒体名单；但标准明确来源等级不等于单条事实为真，核心事实主张须依 6.2 绑定来源等级、原始链接、时间、版本等九项证据要素，形成源级分级与主张级核验的双层结构。

---

## 五、网信办稿源单位名单及转载白名单制度

**【文档名】** 《2025版互联网新闻信息稿源单位名单》及《有关情况说明》  
**发布机构：** 国家互联网信息办公室（中央网信办）  
**版本 / 生效日期：** 2025-08-14 发布；名单数据“截至 2025 年 6 月”，共 1,459 家  
**获取链接：**  
说明页（2025 版）：https://www.cac.gov.cn/2025-08/14/c_1756886951645965.htm  
名单页（2025 版）：https://www.cac.gov.cn/2025-08/14/c_1756886951643180.htm  
说明页（2021 版，含准入条件与动态管理表述）：https://www.cac.gov.cn/2021-10/18/c_1636153145780775.htm  
法规依据：https://www.cac.gov.cn/2017-05/02/c_1120902760.htm  
**文档类型：** 行政名单 + 监管说明

**核心机制：**

1. **法律基础是“许可 + 转载范围”。** 《互联网新闻信息服务管理规定》第五条规定，采编发布、转载、传播平台服务均须取得许可；第六条列出许可条件（境内依法设立法人、主要负责人/总编辑为中国公民、专职新闻编辑/内容审核/技术保障人员、管理制度、信息安全制度、场所设施资金等）；第十五条规定转载“应当转载中央新闻单位或省、自治区、直辖市直属新闻单位等国家规定范围内的单位发布的新闻信息”，并注明来源、原作者、原标题、编辑真实姓名，保证可追溯。
2. **名单是“国家规定范围”的行政化清单。** 2025 版共 1,459 家，分为：中央新闻网站和重点理论网站 31 家；中央新闻单位及其主管主办报刊网站 86 家；中央和国家机关、群团组织等主管主办报刊网站 117 家；其他单位主管主办报刊网站 18 家；中央和国家机关、群团组织等政务发布平台 90 家；地方新闻网站 513 家；地方新闻单位 573 家；省级政务发布平台 31 家。
3. **功能是“转载来源白名单”，但官方文本不用“白名单”一词。** 说明页明确：“互联网新闻信息服务提供者转载新闻信息的，应当转载稿源单位发布的新闻信息。” 这实际上把名单变成了转载服务的可接受来源集合；但官方文件使用的是“稿源单位名单”，不是“白名单”。项目中若用“转载白名单”，应注明这是功能性俗称。
4. **动态调整：** 说明页明确“将继续强化对名单的动态管理，定期对名单进行复核更新”：名称变化的更名；已停止运营、长期未更新、已被取消许可的，以及存在违法违规、违反宣传管理要求造成恶劣影响、严重导向问题或信息安全责任事故、多次被通报未整改的单位，撤出名单；同时“将一些契合形势需求、符合申报条件的单位增补纳入名单”。
5. **准入条件的两层结构：** 第一层是《规定》第六条的许可条件；第二层是名单分类所体现的“新闻单位/新闻网站/政务发布平台”身份。2021 年官方说明进一步明确三类可申请主体：“具有互联网新闻信息采编发布服务资质的互联网新闻信息服务单位，依法设立的报刊社、广播电台、电视台、通讯社和新闻电影制片厂等从事新闻采编业务的单位，党政机关开设的官方发布平台等三类单位可申请加入《互联网新闻信息稿源单位名单》。”中央新闻网站/中央新闻单位等向国家网信办提交书面申请，地方新闻网站/地方新闻单位向省级网信办提交，经审核后报国家网信办审批。说明页还指出，稿源单位取得许可的“服务形式不定期更新”，更新后的名单只列主体（报纸、期刊、通讯社、广播电台、电视台、互联网站），许可服务形式统一纳入名单范围，具体许可信息可在“全国网信政务办事大厅”查询。
6. **粒度是“单位”，不是页面、不是单条新闻。** 名单认证的是发布主体的资质与许可状态；它不评价该单位每一篇报道的真实性、准确性或商业推广意图。
7. **版本与覆盖变化（可作为动态调整的实证）：**

| 版本 | 数量 | 主要变化 |
|---|---|---|
| 2016 版 | 2021 版说明未给出具体数，仅称 2021 版总量是“此前的近 4 倍” | 2021 版发布时同时作废 |
| 2021-10 版 | 1,358 家 | 首次纳入公众账号和应用程序；首次纳入 10 家县级融媒体中心；明确三类可申请主体 |
| 2025-06 版 | 1,459 家 | 改为只列主体，许可服务形式统一纳入；分类细化为 8 类 |

按 2025 版官方分类加总：地方新闻网站 513 + 地方新闻单位 573 = 1,086 家，占 74.5%；中央新闻网站/中央新闻单位/中央报刊网站/中央政务平台合计 342 家，占 23.4%；省级政务发布平台 31 家，占 2.1%。这说明名单覆盖以地方新闻单位/网站为主，中央级与政务平台为辅。

**可直接引用的原文片段：**

> “名单涵盖稿源单位1459家，包括：中央新闻网站和重点理论网站31家，中央新闻单位及其主管主办的报刊网站86家，中央和国家机关、群团组织等主管主办的报刊网站117家，其他单位主管主办的报刊网站18家，中央和国家机关、群团组织等政务发布平台90家，地方新闻网站513家，地方新闻单位573家，省级政务发布平台31家。互联网新闻信息服务提供者转载新闻信息的，应当转载稿源单位发布的新闻信息。”（说明页）

> “下一步，国家网信办将继续强化对名单的动态管理，定期对名单进行复核更新，对名称发生变化的稿源单位进行更名，将已停止运营、长期未更新、已被取消互联网新闻信息服务许可的，以及存在违法违规行为、违反宣传管理要求造成恶劣影响、出现严重导向问题或信息安全责任事故、多次被通报而未能及时整改的单位撤出名单。同时，在复核更新的基础上，将一些契合形势需求、符合申报条件的单位增补纳入名单。”（说明页）

> “互联网新闻信息服务提供者转载新闻信息，应当转载中央新闻单位或省、自治区、直辖市直属新闻单位等国家规定范围内的单位发布的新闻信息，注明新闻信息来源、原作者、原标题、编辑真实姓名等，不得歪曲、篡改标题原意和新闻信息内容，并保证新闻信息来源可追溯。”（《规定》第十五条）

> “通过互联网站、应用程序、论坛、博客、微博客、公众账号、即时通信工具、网络直播等形式向社会公众提供互联网新闻信息服务，应当取得互联网新闻信息服务许可，禁止未经许可或超越许可范围开展互联网新闻信息服务活动。”（《规定》第五条）

> “申请互联网新闻信息服务许可，应当具备下列条件：（一）在中华人民共和国境内依法设立的法人；（二）主要负责人、总编辑是中国公民；（三）有与服务相适应的专职新闻编辑人员、内容审核人员和技术保障人员；（四）有健全的互联网新闻信息服务管理制度；（五）有健全的信息安全管理制度和安全可控的技术保障措施；（六）有与服务相适应的场所、设施和资金。”（《规定》第六条）

> “具有互联网新闻信息采编发布服务资质的互联网新闻信息服务单位，依法设立的报刊社、广播电台、电视台、通讯社和新闻电影制片厂等从事新闻采编业务的单位，党政机关开设的官方发布平台等三类单位可申请加入《互联网新闻信息稿源单位名单》。”（2021-10-20 说明页）

> “名单涵盖中央新闻网站、中央新闻单位、行业媒体、地方新闻网站、地方新闻单位和政务发布平台等共1358家稿源单位。2016版《互联网新闻信息稿源单位名单》同时作废。”（2021-10-20 说明页）

> “对稿源单位名单实行全程动态管理，‘有进有出’。”（2021-10-20 说明页）

**已知的批评或失效案例：**

- **单位级 ≠ 页面级 ≠ claim 级。** 名单只证明“这个主体有资格发布新闻信息”，不证明“这篇报道为真”“这条 claim 有证据”。把它当作内容可信度评级，是典型的概念滑移。
- **来源合法 ≠ 内容真实。** 转载自名单单位可以满足“来源合规/可追溯”，但仍可能转载虚假、过期、被商业公关操纵的新闻；《规定》第十五条管的是来源范围与标注义务，不是事实核验义务。
- **覆盖范围有限且偏新闻信息。** 1,459 家主要覆盖新闻单位、新闻网站与政务发布平台；大量商业网站、垂直媒体、自媒体、学术/专业数据库不在其中。生成式搜索引用的很多内容（产品页、论文、行业报告、用户评论）根本不适用该名单。
- **“白名单”是功能性俗称。** 在本次获取到的官方文本中未见“白名单”表述；若申报书使用该词，建议写成“稿源单位名单（业界俗称转载白名单）”，避免把俗称当制度名称。
- **动态调整是行政复核，不是实时内容监测。** “定期复核”无法跟上生成式搜索中的实时语料投毒、伪共识、答案霸权；它解决的是主体资格与导向问题，不是内容层的操纵问题。
- **公开学术评估未获取。** 本次检索未找到针对该名单的独立实证研究；以上主要是文本机制分析，不作为“已证实的失效案例”。

**与本项目的关系：**

对应 **Q1**。它展示了另一种域名/主体级治理：不是商业评级，而是行政许可 + 转载来源白名单。可用于论证：**“白名单”只能解决来源合法性与可追溯性，不能解决单篇内容真实性与生成式答案中的商业操纵**；同时其 1,459 家的覆盖规模说明，任何主体级名单都无法覆盖生成式搜索的长尾信源。2021 版 1,358 → 2025 版 1,459，四年仅增 101 家；相对于生成式搜索的信源更新速度，行政名单的扩容是缓慢的。

**可写入申报书的表述（150 字以内）：**

> 国家网信办《互联网新闻信息稿源单位名单》（2025 版，1459 家）以新闻单位、新闻网站及互联网新闻信息服务许可为基础，按中央/地方、网站/单位、政务平台分类；转载服务只能转载名单单位发布的新闻信息，名单定期复核、动态增删。其功能是行政化的转载来源白名单，而非内容质量评级。

---

## 六、其他信源分级实践（择要）

### 6a. Media Bias/Fact Check（MBFC）

**【文档名】** *Methodology*（方法说明）  
**发布机构：** Media Bias/Fact Check  
**版本 / 生效日期：** 方法页称“Beginning January 1, 2025, all newly reviewed and re-reviewed sources are evaluated using MBFC’s updated methodology”；页面未标注最近修订日期  
**获取链接：** https://mediabiasfactcheck.com/methodology/  
**文档类型：** 方法说明（独立媒体评级网站）

**核心机制：**

- 对象是“媒体机构/来源”（source-level），不是单篇文章。
- 两套独立评分：
  - **Bias**：-10（Extreme Left）至 +10（Extreme Right），由四个加权类别合成：Economic System 35%、Social Progressive Liberalism vs. Traditional Social Conservatism 35%、Straight News Reporting Balance 15%、Editorial Bias 15%。
  - **Factual Reporting**：0–10，0 为 Very High、10 为 Very Low；由 Failed Fact Checks 40%、Sourcing 25%、Transparency 25%、One-Sidedness/Omission 10% 合成。
- 评估样本至少 10 条标题 + 5 篇完整报道；允许在争议大、档案大、所有权不清等情况下扩大样本；所有研究、评估、评分由人类完成，AI 只用于文字编辑。
- 第三方研究（arXiv:2607.12108）复原出 MBFC 的 credibility 复合评分（事实性、偏向、流量/年限、新闻自由，分为 High/Medium/Low）；该权重未被官方方法页完整公开，论文对其分箱与嵌套逻辑提出批评。
- 官方明确“apply the data within its intended source-level scope”。

**可直接引用的原文片段：**

> “Beginning January 1, 2025, all newly reviewed and re-reviewed sources are evaluated using MBFC’s updated methodology. The methodology is designed to systematically assess media outlets’ ideological bias and factual reliability through a transparent, weighted scoring system that covers political, social, and journalistic dimensions.”（方法页，Objective）

> “To ensure a thorough and accurate evaluation, our methodology requires reviewing a minimum of 10 headlines and 5 full news stories from each source.”（方法页，Comprehensive Evaluation）

> “The placement of a source on the Left-Right Bias Scale is determined by a weighted composite score derived from four categories: Economic System (35%), Social Progressive Liberalism vs. Traditional Social Conservatism (35%), Straight News Reporting Balance (15%), and Editorial Bias (15%).”（方法页，Bias Scoring System）

> “The factual reporting score is derived from four weighted categories: Failed Fact Checks (40%), Sourcing (25%), Transparency (25%), and One-Sidedness/Omission (10%).”（方法页，Factual Reporting Scoring System）

> “Researchers using MBFC data should review the methodology, understand that ratings are structured human assessments, and apply the data within its intended source-level scope.”（方法页，Comprehensive Evaluation）

**已知的批评或失效案例：**

- 2026 年论文 *Stop using Media Bias/Fact Check in research*（arXiv:2607.12108）直接批评其方法：作者称 “We argue that MBFC’s data is not accurate, but specious.” 论文还指出其评分区间分箱不规则、原始量表不可访问、factual 分数中含 10% 的 one-sidedness 与 bias 概念难分、credibility 复合评分存在嵌套覆盖逻辑。（https://arxiv.org/abs/2607.12108）
- MBFC 方法页称，2026 年一项引用研究识别出 372 篇学术论文使用 MBFC，其中 263 篇与 misinformation 研究相关。这说明其数据在学界被广泛使用，但不等于其构念效度已被证明；2026 年论文正是对此提出反驳。
- 官方自己承认方法“primarily tailored to the political landscape of the United States”，跨政治体系适用性有限。
- 源级评分无法区分同一机构内不同栏目、不同作者、不同文章的质量差异；这与 NewsGuard、Wikipedia RSP 的粒度问题同构。

**与本项目的关系：** 对应 **Q1**。它提供“偏向 + 事实性”两轴分离的站点级评分样本，可用于比较“单一可信度分数”与“多维评级”的差异，并作为“源级评分不可直接用于 claim 级判断”的例证。

**可写入申报书的表述（150 字以内）：**

> MBFC 以媒体机构为单位，将政治偏向（经济 35%、社会 35%、报道平衡 15%、社论 15%，-10 至 +10）与事实性（失败核查 40%、信源 25%、透明度 25%、片面性 10%，0–10）分开评分；其方法页明确要求按 source-level scope 使用。

---

### 6b. Credibility Coalition 与 W3C Credibility Signals

**【文档名】** *A Structured Response to Misinformation: Defining and Annotating Credibility Indicators in News Articles*（2018）；*Credibility Signals*（W3C Editor's Draft, 2018-10-21）  
**发布机构：** Credibility Coalition（论文作者群，含 MIT CSAIL、W3C、Meedan、Climate Feedback 等）；W3C Credible Web Community Group（由 Credibility Coalition 推动成立）  
**版本 / 生效日期：** 论文 WWW '18（2018-04）；W3C 草案 2018-10-21（Editor's Draft，非正式标准）  
**获取链接：** https://dl.acm.org/doi/fullHtml/10.1145/3184558.3188731 ；https://w3c.github.io/credweb/signals-20181021/  
**文档类型：** 研究 + 社区草案（指标清单，不是评级产品）

**核心机制：**

- 2018 年论文提出 **16 项文章级可信度指标**，分为“内容指标”（如标题代表性、标题党、外部专家引述、组织/研究引用等）与“外部来源/元数据指标”；由多元专家群体经数月讨论定义，并用 6 名受训标注者对 40 篇文章做试点标注。
- W3C Credible Web CG 将其扩展为 **credibility signals** 清单，按主体类型组织：Claim、Text、Article 等；2018 草案的摘要称其“specifies various types of information, called credibility signals, which are considered potentially useful in assessing credibility of online information.” 相关综述称该清单含 200 余项信号。
- 它不是统一分数：信号是可观察、可计算、可组合的“证据项”，供平台、事实核查者、研究者自行加权；W3C 草案明确说 publication as an Editor's Draft “does not imply endorsement by the W3C Membership”，且“inappropriate to cite this document as other than work in progress”。

**可直接引用的原文片段：**

> “In this work, we presented a set of 16 indicators of article credibility, focused on article content as well as external sources and article metadata, refined over several months by a diverse coalition of media experts.”（论文 §8 Conclusion）

> “This document specifies various types of information, called credibility signals, which are considered potentially useful in assessing credibility of online information.”（W3C 草案 Abstract）

> “One should also consider how the overall ecosystem of content producers and consumers might be changed by credibility tools adopting the signal. Once attackers see it’s being used, a signal that works well today might stop working, or even be used to make things worse.”（W3C 草案 §1.4.3 “Feedback Risks (‘Gameability’)”）

**已知的批评或失效案例：**

- **可博弈性被写入草案本身。** 上述 §1.4.3 直接承认：一旦攻击者发现某信号被采用，今天有效的信号可能失效，甚至被反向利用。这与本项目关心的“商业可见度操纵”高度同构。
- **未产品化、更新停滞。** W3C 草案是 2018 年 Editor's Draft，明确“work in progress”；2018 年论文的标注样本只有 40 篇、6 名标注者，属于概念验证，不是大规模验证。
- **信号清单 ≠ 判定规则。** 它没有统一阈值、权重或裁决程序；不同平台可以选不同信号、不同权重，因此“可信度”仍不可比。

**与本项目的关系：** 对应 **Q2/Q3**。它提供了“页面/文章/claim 多主体信号”的中间层思路：不直接给域名或站点打分，而是把可观察证据拆成信号，供不同防御方组合。这对设计“可解释、可复核”的生成式搜索防御指标有方法借鉴意义，但其游戏化警告也提示：公开信号会被优化。

**可写入申报书的表述（150 字以内）：**

> Credibility Coalition 于 2018 年提出 16 项文章级可信度指标（含标题代表性、标题党、外部专家引述等），W3C Credible Web CG 后将其扩展为按 Claim、Text、Article 组织的 200 余项 credibility signals；其产出是信号清单，不是统一分数或评级产品。

---

### 6c. ClaimReview schema

**【文档名】** *ClaimReview*（schema.org 类型）；Google *事实核查结构化数据*文档  
**发布机构：** schema.org（Google、Microsoft、Yahoo、Yandex 共同发起）；Google Search Central  
**版本 / 生效日期：** schema.org 为持续维护的词汇表，无固定版本号；Google 文档页脚标注“最后更新时间 (UTC)：2026-09-15”  
**获取链接：** https://schema.org/ClaimReview ；https://developers.google.com/search/docs/appearance/structured-data/factcheck  
**文档类型：** 技术规范（结构化数据 Schema）+ 平台实现指南

**核心机制：**

- 对象是**单条 claim**：`ClaimReview` 是“A fact-checking review of claims made (or reported) in some creative work (referenced via itemReviewed).”
- 关键字段：`claimReviewed`（被核查声明的简短摘要）、`itemReviewed`（被核查的 Claim 对象）、`reviewRating`（评级，含 `ratingExplanation`、`alternateName` 等）、`author`/`publisher`（核查机构）、`url`（完整事实核查报道）。
- Google 的要求：一个页面只能有一个 `ClaimReview` 元素；必须提供完整核查或至少简短摘要；同一核查只能在一个 URL 上；来源与方法须可追踪；Google 不保证一定展示，即使富媒体结果测试通过。
- 评级用词由发布方给出（如“属实/大部分属实/误导性”等），schema 不规定“真相等级”的统一定义，也不审核核查机构资质。

**可直接引用的原文片段：**

> “A fact-checking review of claims made (or reported) in some creative work (referenced via itemReviewed).”（schema.org ClaimReview 定义）

> “如果您的某个网页会对他人的声明进行审核，您可以在该网页中添加 `ClaimReview` 结构化数据。使用 `ClaimReview` 结构化数据后，当您的网页出现在与该声明相关的 Google 搜索结果中时，系统可以在搜索结果中显示您的事实核查的摘要版本。”（Google 文档，引言）

> “Google 不保证事实核查一定会显示在搜索结果中，即使富媒体搜索结果测试显示您的网页已正确地添加标记，也是如此。结构化数据的使用使相应功能可以显示，但并不保证一定会显示。”（Google 文档，指南）

> “若要显示为单条事实核查富媒体搜索结果，一个网页必须只包含一个 `ClaimReview` 元素。如果您为一个网页添加多个 `ClaimReview` 元素，那么该网页将无法显示为单条事实核查富媒体搜索结果。”（Google 文档，指南）

**已知的批评或失效案例：**

- **发布方自定标准。** Schema 只提供字段，不提供“谁有资格做事实核查”“什么算属实”的规范；平台展示的是发布方的评级，不是平台独立裁决。
- **覆盖稀疏、展示不确定。** Google 明确不保证展示；事实核查通常只覆盖高关注度的 claim，无法覆盖生成式搜索中的长尾商业 claim。
- **粒度极细，难以规模化。** 一个页面一个 ClaimReview，适合单条核查，不适合对整站或整篇长文做可信度评级；这与域名级/站点级体系正好相反。
- **可被 markup 操纵的风险。** 只要满足字段与内容要求，发布方即可标注；平台主要靠算法与人工质量指南筛选，而非预先认证核查机构。

**与本项目的关系：** 对应 **Q2**。它证明“claim 级”判定在技术上是可行的，且已被搜索平台消费；但其标准由发布方自定、覆盖稀疏，说明 claim 级治理不能替代源级先验，二者需要组合。

**可写入申报书的表述（150 字以内）：**

> schema.org 的 ClaimReview 以单条声明为对象，要求 claimReviewed、itemReviewed、reviewRating 等字段，由发布核查的机构自行标注；Google 仅在满足条件时展示摘要，且不保证展示。它把粒度下沉到 claim，但核查机构资质与评级标准仍由发布方自定。

---

### 6d. The Trust Project 的 Trust Indicators

**【文档名】** *The 8 Trust Indicators*（八项信任指标）  
**发布机构：** The Trust Project（新闻业联盟，创始人为 Sally Lehrman；合作方包括多家新闻机构）  
**版本 / 生效日期：** 持续维护；页面未标注版本号  
**获取链接：** https://thetrustproject.org/trust-indicators/  
**文档类型：** 行业自律标准 / 披露框架

**核心机制：**

- 八项指标：Best Practices（谁在背后、是否遵守独立/准确/诚实的编辑规范、使命与资金来源）；Journalist Expertise（作者资质与专业声誉）；Labels（新闻/评论/广告等标签）；References（信源与原始材料）；Methods（报道方法与过程）；Locally Sourced（本地知识与现场性）；Diverse Voices（多元声音）；Actionable Feedback（反馈与纠错）。
- 它不是 0–100 分，也不是“真/假”裁决；它要求新闻机构在站点和报道层面**披露**这些信息，并通过合规检查后展示 Trust Mark。
- 平台侧使用：FAQ 称 “Digital platforms, including Google, Facebook and Bing, use the Trust Indicators and the machine-readable signals associated with them in various ways.” 也就是说，Trust Indicators 不仅是给人看的披露，也被平台以机器可读信号消费。
- 对象是“新闻机构 + 单篇报道的披露状态”，不是任意网络内容；对生成式搜索中的商业推广、产品页、自媒体不适用。

**可直接引用的原文片段：**

> “The Trust Project built the Trust Indicators by asking people what they value in the news – and what wins and loses their trust. Then we married their insights with bedrock journalism values to come up with eight core disclosures that every reader, listener and viewer deserves to know.”（官网首页 #indicators）

> “If approved, we place you in an implementation cohort, where we guide you and other news outlets to incorporate the Trust Indicators and the commitments they represent into their newsgathering. After a final compliance check, you may go live with the Trust Indicators and use our Trust Mark.”（FAQ 页）

> “We check compliance on all approved news sites before they go live with the Trust Indicators and recheck them on an ad hoc basis.”（FAQ 页，https://thetrustproject.org/faq）

> “Digital platforms, including Google, Facebook and Bing, use the Trust Indicators and the machine-readable signals associated with them in various ways.”（FAQ 页）

**已知的批评或失效案例：**

- **披露 ≠ 真实。** 八项指标衡量“是否公开规则、信源、方法、纠错渠道”，不衡量单篇报道的事实准确性；一个机构可以完整披露却仍然犯错。
- **自报 + 合规检查，非持续内容评级。** 它依赖机构自报与入盟合规检查，缺少对每篇报道的独立、持续核验；对恶意行为者，披露可以成为“信任表演”。
- **适用范围窄。** 主要面向新闻机构，无法覆盖生成式搜索中大量非新闻信源（产品页、白皮书、用户评论、聚合站）。
- **无分数、难比较。** 八项指标是有/无/部分有的披露项，没有统一权重，跨机构比较能力弱。

**与本项目的关系：** 对应 **Q2/Q3**。它提供了“披露型”治理思路：不直接判定真假，而是让用户/平台看见“谁、凭什么、怎么做的”。这对生成式搜索的“来源可解释性”有借鉴意义，但无法单独承担反操纵任务。

**可写入申报书的表述（150 字以内）：**

> Trust Project 的 8 项 Trust Indicators 以披露为核心，涵盖最佳实践、记者专业、内容标签、信源、方法、本地性、多元声音与可行动反馈，通过新闻机构自报与合规审核展示 Trust Mark；它不产出 0–100 分，也不对单篇内容真伪作独立裁决。

---

### 6e. 四项实践的维度差异（速览）

| 体系 | 分级对象 | 主要维度 | 输出形态 | 判定方式 |
|---|---|---|---|---|
| MBFC | 媒体机构 | 政治偏向（4 子项）+ 事实性（4 子项）+ 流量/年限/新闻自由（第三方复原的 credibility 合成） | 偏向 -10~+10；事实性 0–10；credibility 高/中/低 | 人工编辑按公开量表 |
| Credibility Coalition / W3C | 文章 / claim / 来源 | 内容信号（标题、引述、引用等）+ 外部/元数据信号，共 16 项起、扩展至 200+ signals | 信号清单，无统一分数 | 专家定义 + 人工/自动标注 |
| ClaimReview | 单条 claim | 声明摘要、被核查对象、评级、核查机构、方法/来源 | 结构化 JSON-LD + 发布方评级 | 发布方自报，平台算法筛选展示 |
| Trust Project | 新闻机构 / 报道 | 8 项披露指标（最佳实践、专业、标签、信源、方法、本地、多元、反馈） | Trust Mark + 披露内容，无分数 | 自报 + 入盟合规检查 |

---

## 七、跨文档比较

### 7.1 总表

| 体系 | 分级粒度 | 判定依据 | 阈值 / 输出 | 更新机制 | 主要失效点 |
|---|---|---|---|---|---|
| Google QRG | 单页（站点声誉作为输入） | 人工评级员按指南判断 | 5 级 + 4 个半级，无数值阈值 | 版本式更新（当前 2025-09-11） | 主观滑尺；非排名算法；域名声誉可被寄生套利 |
| Wikipedia RSP | 域名/站点，附内容子类、时段、作者等限定 | 社群共识（RSN/RfC） | 5 类状态 + 讨论摘要 | 持续讨论；“共识可变”；四年未讨论标记 stale | 覆盖稀疏（880 个域名，2025 论文口径；1,193 个分类计数，2023 口径）；域名级；跨语言不一致；共识滞后 |
| NewsGuard | 站点 | 记者人工按 9 项标准 | 0–100；60 分红线（原红/绿） | 定期复核；方法页 2026-04-14 | 二值化；单站标签覆盖全站；样本争议；政治压力 |
| T/CAPT 026 | 来源 A–D + 单条 claim | 规范符合性审核 + 人工证据核验 | A/B/C/D；6.2 九要素 | 标准 2026；11.4 修订；来源动态复核 | 新标准未实证；GEO 名单未发布；编制说明缺失；人工边界 |
| CAC 名单 | 稿源单位（法人/网站） | 行政许可 + 新闻单位资质 | 在/不在名单 | 定期复核、动态增删 | 单位级；只覆盖新闻信息；不代表单篇真实 |
| MBFC | 媒体机构 | 人工编辑按两套加权量表 | 偏向 -10~+10；事实性 0–10；credibility 等级（第三方复原） | 滚动复核 | 源级；量表分箱不透明；美国中心 |
| Credibility Coalition / W3C | 文章 / claim / 来源多主体 | 专家定义的信号清单 | 无统一分数 | 2018 草案后基本停滞 | 信号可博弈；未产品化；样本小 |
| ClaimReview | 单条 claim | 发布方自报结构化数据 | 发布方评级 | schema/Google 文档持续更新 | 发布方自定标准；覆盖稀疏；不保证展示 |
| Trust Project | 新闻机构 / 报道 | 自报 + 合规检查 | 8 项披露，无分数 | 联盟持续维护 | 披露不等于真实；无独立内容裁决 |

### 7.2 分级粒度的差异

九个体系大致落在四个粒度层：

1. **单位/主体级：** CAC 名单（稿源单位）、NewsGuard（站点）、MBFC（媒体机构）、Wikipedia RSP（域名，附条件）。它们回答的是“这个主体/域名总体上是否可信/是否有资格”，适合做准入、广告投放、检索召回的先验，但不能直接回答“这句话是否真实”。
2. **页面级：** Google QRG。它回答“这个页面是否达成其目的、是否可信、是否应判 Lowest”，但仍把站点声誉作为输入，且是序数判断而非分数。
3. **文章/claim 级：** ClaimReview、Credibility Coalition 的文章指标、T/CAPT 的 6.2 证据绑定。它们回答“这条声明/这篇文章的证据是否充分”，适合做事实核查与生成式答案的引用校验。
4. **信号级：** W3C credibility signals。它不直接给结论，而是提供可观察证据项，供不同主体组合。

**关键结论：** 粒度越粗，越适合规模化准入，越不适合裁决单条 claim；粒度越细，越接近真实性判断，越难规模化、越依赖人工/证据链。T/CAPT 的“6.3 源级 + 6.2 claim 级”是少数明确把两层拼起来的规范；Google 的“页面级 + 站点声誉输入”则是把粗粒度先验嵌入细粒度判断。

### 7.3 判定依据的差异

- **纯人工判断：** Google QRG（评级员）、Wikipedia RSP（编辑共识）、NewsGuard（记者/编辑）、MBFC（编辑）。共同点是可解释性较强、可处理语境，但成本高、主观性、难以实时。
- **行政/合规判断：** CAC 名单（许可与资质）、T/CAPT（规范符合性 + 审核记录）。共同点是可执行、可追责，但只覆盖“程序合规”，不直接判断内容真假。
- **自报 + 平台筛选：** ClaimReview（发布方 markup + Google 算法展示）、Trust Project（机构自报 + 合规检查）。共同点是轻量、可扩展，但把标准制定权部分交给了被评方。
- **专家定义信号 + 人工/自动标注：** Credibility Coalition / W3C。共同点是灵活、可组合，但没有统一阈值，容易被“信号优化”博弈。

**关键结论：** 没有一种判定依据同时具备“可规模化、可解释、可裁决 claim 真假”三件事。实际系统通常是混合：粗粒度先验（名单/域名/站点）负责召回与准入，细粒度证据（claim/页面）负责裁决。

### 7.4 更新机制的差异

- **版本式：** Google QRG（2025-09-11）、T/CAPT（2026 版，11.4 修订机制）。
- **持续共识式：** Wikipedia RSP（RSN/RfC 随时讨论；四年未讨论标 stale；2026-10-28 仍在修订）。
- **商业周期式：** NewsGuard（定期复核，方法页 2026-04-14）、MBFC（滚动复核）。
- **行政复核式：** CAC 名单（定期复核、动态增删）。
- **草案/联盟式：** W3C signals（2018 草案后基本停滞）、Trust Project（联盟维护）、ClaimReview（schema/平台文档持续小步更新）。

**关键结论：** 操纵手法的更新速度快于大多数评级体系的更新周期。年度/定期复核适合稳定主体，不适合实时生成式语料；持续共识式更灵活，但依赖社区活跃度；行政复核式最可执行，但最不敏感于内容层变化。

### 7.5 共同暴露的困难

1. **粒度错配是核心困难。** 所有体系都面临“源级结论能否传递到 claim 级”的问题。T/CAPT 注 1 把这个困难写成了规范语言；NewsGuard 的 Consortium 案、Google 的 site reputation abuse、Wikipedia RSP 的域名级标签，都是同一困难的不同表现。
2. **公开标准必然可博弈。** 标准越公开、越可解释，越容易被优化。W3C 草案的 “Gameability” 段落、Google 的 parasite SEO、T/CAPT 的“语料投毒/伪共识/答案霸权”都说明：可信度信号一旦成为排名/引用信号，就会产生针对该信号的操纵产业。
3. **覆盖与长尾。** Wikipedia RSP 只有 880 个域名（2025 论文口径；2023 年分类计数为 1,193 个条目）；CAC 名单 1,459 家；NewsGuard 覆盖数千站点；MBFC 约 9,000 个来源（第三方研究口径）。相对于生成式搜索可检索的海量网页，所有名单都是稀疏的。未被评级的长尾恰恰是操纵者最容易进入的空间。
4. **更新滞后。** 评级周期（版本式/定期/共识）与操纵周期（实时/批量/多平台）不匹配。NewsGuard 的“报告会 stale”、Wikipedia 的“stale discussions”、Google 的“deceptive websites continue to evolve”都是自认。
5. **判定依据的政治性。** NewsGuard 面临“反保守派偏向”指控；MBFC 被批评为美国中心且方法不透明；Wikipedia RSP 的跨语言适用性被实证研究质疑；CAC 名单是行政监管体系的一部分。任何“可信度”体系都不是价值中立的，申报书应把“谁的标准、谁的裁决、谁的救济”写清楚。
6. **二值化/阈值的 cliff effect。** NewsGuard 的 60 分红线、Google 的 Lowest 一票否决、T/CAPT 的 A–D 四级，都会在阈值附近产生“差一分/差一级就完全不同”的效果。NewsGuard 自己放弃红绿二值化，正说明阈值化会损失 nuance。
7. **“可信”与“真实”的概念滑移。** 多数体系评的是“来源可信度/透明度/专业性”，不是“这条 claim 为真”。申报书必须把 source credibility、page quality、claim truth 三个变量分开，否则会把“来源可信”误写成“内容真实”。

### 7.6 对本项目的直接启示

- **防御设计应采用“源级先验 + claim 级证据”的双层结构**，而不是二选一。T/CAPT 的 6.3 + 6.2 是目前最接近的规范样本；Google 的页面级 + 站点声誉输入是搜索侧的样本。
- **域名/站点级名单只能做召回与准入，不能做最终裁决。** 需要为每条被引用的 claim 保留来源等级、原始链接、时间、版本、核验责任人等证据要素；否则无法区分“来自可信站点的错误信息”。
- **评估指标要分开：** 来源可信度（source-level）、页面质量（page-level）、主张真实性（claim-level）、生态影响（ecosystem-level）。T/CAPT 8.3 的五类指标可作为参照。
- **必须监测“被引用后的操纵”。** 语料投毒、伪共识、答案霸权、提示词注入等，不是静态文本质量评级能覆盖的；需要全链路追溯、异常熔断与红队测试。
- **公开标准要预设博弈。** 任何公开的权重/阈值都会被优化；防御方需要保留非公开的异常检测信号，并定期轮换/复核。

---

## 八、未完成与待核事项

1. **T/CAPT 026—2026《编制说明》：未获取到原文。** 卡点：全国团体标准信息平台详情页 `files` 字段为空，只有标准正文预览；中国新闻技联官网未见对应征求意见函及编制说明附件。已用新华网官方发布稿补充“制定背景/审查意见”，但已明确标注其性质，未冒充《编制说明》原文。若需原文，建议向归口单位索取。
2. **T/CAPT 日期口径不一致：** 标准封面为 2026-08-11 发布、2026-08-12 实施；ttbz 元数据为 2026-08-25 公布、2026-08-12 发布/实施；SPC 页面为 2026-08-12 发布。引用时以封面为准并加注。
3. **Google QRG 版本：** 本卡以官方 PDF 封面所载 2025-09-11 版为准；检索日未见 2026 年新版官方 PDF。若后续更新，应重新核对页码。
4. **NewsGuard 政治争议：** 2024 年美国众议院监督委员会的调查与“反保守派偏向”指控，属于公开报道中的争议，未被司法或独立机构定性；本卡只作为“争议案例”记录，不作为“已证实误判”。
5. **CAC 名单的独立学术评估：** 本次检索未获取到针对该名单的实证研究；第五卡的“失效点”主要是文本机制分析，已标注。
6. **链接核验：** 除 Press Gazette 的 MailOnline 报道对自动抓取返回 403 外，其余链接均为本次实际打开或下载成功；该报道的关键事实（“We were wrong”、评级上调）已由 BBC 报道与搜索摘要交叉验证，链接本身真实存在。

---

## 九、证据等级与可引用性

| 文档 | 证据类型 | 可直接引用性 | 备注 |
|---|---|---|---|
| Google QRG | 一手官方 PDF | 可直接引用条文与页码 | 2025-09-11 版；页码随版本可能变化 |
| Wikipedia RSP | 一手社群页面 + 一手 WMF 声明 + 同行评议论文 | 页面规则可直接引用；学术评价为二手 | 页面持续修订，引用需注明修订时间 |
| NewsGuard | 一手方法页 + 新闻报导/出版商回应 | 方法可直接引用；争议须标注“原告/出版商主张” | MailOnline 有评级方承认；Consortium 案法院以 actual malice 驳回 |
| T/CAPT 026—2026 | 一手标准正文 + 官方发布稿 | 标准条款可直接引用；背景只能引发布稿 | 《编制说明》未获取，不能冒充原文 |
| CAC 名单/规章 | 一手官方名单、说明、规章 | 可直接引用 | 2021 与 2025 版本须分开；2021 版给出准入条件 |
| MBFC | 一手方法页 + 第三方论文 | 方法可直接引用；credibility 复合评分须标注第三方复原 | 2026 年论文对其方法有系统批评 |
| Credibility Coalition / W3C | 同行评议论文 + 社区草案 | 论文可引；草案是 work in progress | 草案明确不构成 W3C 背书 |
| ClaimReview | 一手 schema.org + Google 文档 | 可直接引用字段与平台要求 | 平台展示规则会变；不保证展示 |
| Trust Project | 一手框架/FAQ | 可直接引用 | 披露框架，无独立内容裁决 |

**引文类型说明：** 本稿引文分为三类：一手官方文本（Google PDF、T/CAPT 标准、CAC 规章/名单、NewsGuard/MBFC 方法页、Wikipedia RSP 页面、schema.org/Google 文档、Trust Project 页面）、一手机构声明（Wikimedia Foundation 声明）、二手学术/媒体报道（arXiv、ACM、Courthouse News、BBC、Press Gazette、Nieman Lab）。每卡已标注；二手引文不冒充一手原文。

---

**引文体例说明：** 英文引文中的弯引号、拼写与原文一致；中文引文按标准 PDF 原文逐字摘录，仅合并换行。页码为文档印刷页码，网页引文标注章节名。所有“分析/判断”均与“原文/官方宣称”分开表述。

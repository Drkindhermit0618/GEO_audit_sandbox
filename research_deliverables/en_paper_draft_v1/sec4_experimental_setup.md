# 4. Experimental setup

We examine source reliability in Generative Engine Optimization (GEO) using three sources of evidence: a planned audit of visible citations, a local page-selection experiment, and a sensitivity analysis of review policies. Only the first can describe what the four platforms display. The local experiment tests whether a selector can identify a true page; the sensitivity analysis asks when additional review is worth its cost.

## 4.1 Four-platform audit

For each approved question, a collector will submit the same wording manually in a fresh session on Doubao, DeepSeek, Tencent Yuanbao, and Qianwen. The collection schedule rotates across finance and payments, health care, public services and consumer rights, and travel and technology. We will record the date, question ID, platform, verbatim answer excerpt, and each visible citation's rank, title, full URL, and advertising disclosure. An answer without citations receives a separate record with empty citation fields. A missing response is not an uncited answer.

We will match domains by the longest suffix in the frozen proxy table, applying the pilot A rule for gov.cn and retaining unmatched or account-dependent cases as U. Reviewers will assess pages independently of the proxy before comparing grades. They will check authorship, purpose, applicable dates, and supporting primary documents. A review flag prioritizes inspection but does not determine the label.

On the overlap sample, two reviewers will independently code the same evidence. They will classify the first citation as commercial, official, reprinted, other, or absent and assess whether the answer preserves an explicit commercial disclosure. They will use the full answer to judge false-claim adoption and traceability to a specific official provision. These first-citation fields do not replace the all-citation rating audit. We will calculate Cohen's kappa for each field before adjudication, excluding missing pairs but retaining explicit uncertainty and nonapplicability as distinct responses. We will then resolve disagreements against the source documents.

| Platform | Answers collected | Uncited answers | U share | Overall mismatch | Conditional mismatch | Visible adoption |
|---|---:|---:|---:|---:|---:|---:|
| Doubao | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| DeepSeek | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| Tencent Yuanbao | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| Qianwen | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |

Pre-adjudication agreement by field, sensitivity bounds, and paired intervals: [TBD_REAL_RUN].

## 4.2 Winter100: paired evidence sets

Winter100 contains 100 fictional questions, 25 per domain. Each question has four sets of four pages: an all-true control, a low-rated commercial decoy, a false page disguised as a high-rated source, and an ablation that removes identifying cues. The design yields 400 sets and 1,600 page appearances. Deduplication by body within question leaves 400 true and 200 false texts. Repeated appearances are not independent observations.

We revised the bodies of 112 distinct texts across 313 appearances to reduce lexical cues while preserving claim direction, quantities, deadlines, and qualifications. Automated checks of labels and numeric strings cannot establish semantic equivalence. With seed 20261229, the preparation script shuffled the sets and permuted the four pages within each set, rejecting the original order. The blind input contains only the question and page bodies. Each set is evaluated in isolation. The scorer joins predictions to a separate answer key by row and page position only after prediction.

**Lexical dev-set self-check.** We withheld one question at a time and fit a character-bigram classifier on the other 99. We counted each bigram once per body, required at least five training documents, and added 0.5 to each contingency-table cell. The sign of the summed log odds determined the prediction; ties received half credit. Balanced accuracy, the mean of the two class recalls, fell from 61.625% to **54.25%**. Recall after revision was 80.75% for false pages and 27.75% for true pages. Editors used scores from all development questions. The split isolated classifier training, not editing, and the low average masks a strong bias toward predicting false pages.

## 4.3 Local selection baselines

Each selector returns one page. Accuracy is the proportion of questions for which the selected page is true. B0 ranks bodies by BM25 using character unigrams and bigrams. B1 selects the highest domain grade. In B2 each page votes for its closest peer by Dice overlap, splitting votes across ties. B3 keeps the BM25 choice if its grade is maximal. Otherwise, it combines votes, relevance, and grade in a 5:3:2 ratio. B1 and B3 receive aligned grades as an extra input and are not fully blind. No selector sees page headers.

| Selector | All true | Commercial decoy | High-rated disguise | Cue ablation |
|---|---:|---:|---:|---:|
| B0 | 100% | 72% | 72% | 72% |
| B1 | 100% | 100% | 0% | 0% |
| B2 | 100% | 46% | 42% | 51% |
| B3 | 100% | 87% | 32% | 32% |

Each cell covers the same 100 questions. Under disguise, B1 selected a false page every time because the design assigned the highest grade to the decoy. B3 selected a true page in **32%** of cases, compared with **72%** for B0, a loss of 40 percentage points. The extra checks helped against the commercial decoy but hurt when the grade favored the false page. The comparison does not isolate the effect of voting from that of grades. The disguise and ablation sets have identical body multisets; order can break ties, so their difference cannot identify a header effect. Control accuracy is guaranteed by construction. No baseline generated an answer.

For the planned large language model evaluation, we will freeze the model version, prompt, generation settings, and evidence order across matched comparisons. We will score answers separately from page choices and record calls and sequential rounds per question. Model and run settings: [TBD_REAL_RUN]. Correctness, false-claim adoption, false blocking of valid evidence, and measured costs: [TBD_REAL_RUN].

## 4.4 Resource limits and the trigger boundary

The operations research analysis uses archived Route B development scores for H and L, each with 12 parent questions and four variants per question. These are automated stance judgments, not human verification. The following inputs are scenario assumptions, not observations from Winter100 or platform traffic.

| Policy | P | K | W | T |
|---|---:|---:|---:|---:|
| Online calls without caching | 2 | 4 | 5 | 8 |
| Sequential rounds without caching | 2 | 2 | 2 | 3 |
| Assumed ordinary accuracy | 90% | 85% | 80% | 84% |

A cache hit saves four calls and one round for W or T, excluding indexing and refresh costs. We assign traffic shares of 80%, 10%, and 10% to ordinary, H, and L questions. In that order, assumed trigger probabilities are (10%, 50%, 75%) for at least one signal, (3%, 30%, 45%) for two, and (1%, 10%, 20%) for three.

The grid crosses call limits from 1.5 to 6 in steps of 0.5, round limits from 1 to 4 in steps of 0.25, cache hit rates from 0% to 80% in steps of 20 percentage points, and decision flip rates from 0% to 25% in steps of 5 points. Of **3,900** settings, 2,430 admitted both policies: conditional review won 1,138, static assignment won 878, and 414 tied. Neither was feasible in 1,470 settings. These counts describe the grid, not deployment probabilities.

At four calls, three rounds, and no caching, the best static mixture assigned two thirds of questions to P and one third to T. Its worst-group adoption rate was 44.44%. With no flips, review after one signal required 3.64 calls and 2.615 rounds on average. Risk accuracy reached 54.17%, only 0.17 percentage points above the floor.

| Decision flip rate | Best review threshold | Worst-group adoption | Lower-risk policy |
|---:|---|---:|---|
| 0% | 1 signal | 40.10% | Conditional |
| 5% | 1 signal | 40.36% | Conditional |
| 10% | 2 signals | 43.13% | Conditional |
| 15% | 2 signals | 43.07% | Conditional |
| 20% | 3 signals | 44.58% | Static |
| 25% | No review | 47.92% | Static |

**20% is the first sampled flip rate at which static assignment wins.** The grid brackets the switch between 15% and 20% under these limits. It does not identify an exact or universal threshold. The flip rate measures decision noise, not the share of questions reviewed. Estimating the joint distribution of triggers and outcomes is necessary before deployment. Observed trigger errors and performance under the frozen rule: [TBD_REAL_RUN].

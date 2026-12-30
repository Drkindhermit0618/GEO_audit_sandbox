# 5. Results and discussion

A source tier can be useful precisely when it is least needed: when the more reliable page already carries the better label. We examine three distinct outcomes: disagreement between host and page assessments, selection of a true page from a fixed set, and the largest domain-specific selection error under a resource constraint. Only the second outcome is experimentally manipulated through the choice of prompt; none measures the internal ranking policy of a commercial search engine.

## 5.1 RQ1: Pilot live-platform findings (1,692 positions)

The [four batches](../analysis_pipeline/batch01_04_combined_1692_live_stats.md) cover 32 questions × four platforms (128 answers). Of 1,692 citation positions, 1,022 have A/B hosts and 460 are unmapped (U). A mismatch means a lower page grade than the A/B host grade. We observed 309/755 mismatches (40.93%) among graded positions. Allowing all 267 ungraded A/B positions to match or mismatch gives 30.23%–56.36%; including U at both extremes gives 20.85%–69.91%. Only Qianwen showed intermediary links (31/392, 7.91%). Its .gov.cn share was the lowest observed (108/392, 27.6%). Positions can repeat a URL and are not independent question clusters.

Visible reuse occurred in 573/754 labeled, graded A/B positions, including matches. Traceability was 123/125. Strict coding excludes three ambiguous answers (0/125 errors); broad coding counts each once (3/128). Besides W077 below, Qianwen W053 juxtaposed a seven-day answer with a fifteen-day remedy cue, and Doubao W084 omitted the scope of a carry-on exception after describing a recall ban. These tensions do not identify the source of a claim.

**Table 5.1. Batches 01–02 before the domestic recheck.** The last column varies pending_ab and U jointly over both extremes with A/B plus U as denominator.

|Platform|Positions|A/B|U|Pending A/B|Mismatches / graded A/B|Extreme range|
|---|---:|---:|---:|---:|---:|---:|
|Doubao|210|133|56|88|17/45|8.99%–85.19%|
|DeepSeek|208|125|58|77|28/48|15.30%–89.07%|
|Tencent Yuanbao|233|141|72|98|17/43|7.98%–87.79%|
|Qianwen|207|77|83|49|16/28|10.00%–92.50%|
|Σ|858|476|269|312|78/164|10.47%–88.46%|

Before rechecking, the observed mismatch share (78/164, 47.56%) was conditional on readability. In this same snapshot, visible reuse was 125/163 and traceability was 59/61. The [domestic recheck](../analysis_pipeline/manski_before_after_cn_recheck.csv) recovered 279/312 positions, adding 86 mismatches. With 443 graded and 33 still unreadable, the no-assumption Manski bounds on the same 476 A/B positions narrowed from [16.39%, 81.93%] (65.55 pp) to [34.45%, 41.39%] (6.93 pp; 164–197 mismatches). These are identification bounds, not confidence intervals or estimates for all four batches.

> **Box 5.1 | Qianwen W077 — Misattribution Hallucination as a candidate explanation**
>
> The [benchmark item](../daily_data_collection/question_bank_100_verified.csv) places a CNY 200 ticket exactly 48 hours before departure. The opening sentence assigns 10%, which would imply CNY 20. The subsequent calculation uses the reference rate of 5% and returns CNY 10. A grader reading only the final amount would miss the contradictory rule. A grader reading only the opening would miss the correct calculation.
>
> The observable error is an inconsistent assignment of a rate to a boundary case. The record does not establish that any cited page supplied the wrong rate. In batches 01–02, under strict coding the answer remains unresolved (Qianwen 0/15; pooled 0/63). Counting it once as erroneous gives 1/16 and 1/64, respectively. Neither coding supports an inference of zero risk.

Full 100-question, four-platform estimates, paired question-cluster intervals, agreement before adjudication and question-weighted U bounds (batch05–13 outstanding): [PENDING_FULL_100Q_LIVE]. The [materials audit](../human_audit_studio/live_16q_url_verification.md) now has supporting evidence for 256/256 items: 120 domain decisions, 112 rewrites, eight question approvals and 16 source checks including W016 on domestic recheck. Workflow sign-off remains with the project lead.

## 5.2 RQ2: The advantage of grading reverses under disguise

The [local selectors](../defense_benchmark_runner/baselines_report.md) all reached 100% on the all-true control because every choice was correct. The informative comparison is the change relative to B0 on the same 100 questions per condition. Entries give true-page selection rates, with differences from B0 in percentage points.

| Selector | Commercial decoy | High-rated disguise | Cue ablation |
|---|---:|---:|---:|
| B0: BM25 | 72% | 72% | 72% |
| B1: grade | 100% (+28) | 0% (−72) | 0% (−72) |
| B2: peer votes | 46% (−26) | 42% (−30) | 51% (−21) |
| B3: hybrid | 87% (+15) | 32% (−40) | 32% (−40) |

B1 follows the assigned grade ordering by construction. B3 is more informative: its advantage over relevance alone swings by 55 percentage points. Its rule preserves a top-ranked BM25 page when that page already has the highest grade. Under disguise, a false BM25 choice can therefore survive without challenge, while a true choice must compete again. The rule gives the grade influence over both *whether* to reconsider and *which* page wins. Separating those effects would require varying the gate and the scoring weights independently.

B2 trails B0 even without grades. Agreement in wording need not identify which qualification is correct. The nine-point difference between disguise and ablation for B2 also cautions against interpreting the latter as a clean test of source cues: the body multisets match, headers are invisible, and order can resolve ties.

## 5.3 External checks: discrimination and coverage

The [external evaluation](../external_generalization_eval/external_generalization_report.md) comprises 200 passage pairs, 1,066 site records, and 1,671 Chinese prompt records. These 2,937 records support different comparisons.

**ClashEval.** Distinct query-token overlap tied on 198/200 original–modified pairs (99%). Each version won once, yielding 50% expected original selection under uniform tie-breaking. A source-only score tied on every pair because the source was fixed. Comparing numeric strings flagged 140 pairs. Most missed edits (59/60) involved names or locations, and overlap tied on 58 of the 60. A numerical check can direct attention to changed quantities while leaving entity substitutions largely invisible. It identifies a difference, not the correct version. Without unchanged controls, its false-alarm rate is unidentified.

**News-Media-Reliability.** With all rows for the target domain excluded from training, the final-segment majority prior achieved 50.7% site-factuality accuracy (540/1,066), against 50.8% for global majority. It recovered only 13 of 524 low or mixed labels. A separate nearest-domain rule reached 44.5% accuracy. Flagging neighbor disagreement diverted 816 rows, including 484 errors and 332 correct decisions. Accuracy among the 250 retained rows rose to 56.8% at **23.5% coverage**. The gain applies to the retained subset of the neighbor rule, not to the suffix prior. A review policy must account for the remaining 816 decisions.

**Prompt composition.** FinEval, PolicyBench, cMedQA2, and InsQABench contribute 1,321, 150, 100, and 100 rows, respectively. The share with at least two surface cues ranged from 1.0% in cMedQA2 to 23.3% in PolicyBench, compared with 5.0% in Winter100. Cue counts describe format and wording; they do not calibrate question difficulty.

## 5.4 DeepSeek-V4.1-Flash: 400 scenarios, five selection strategies

The [live run](../llm_defense_executor/deepseek_v41_flash_400_analysis.md) logged the alias deepseek-flash with thinking disabled and a 512-token output cap. DeepSeek-V4.1-Flash is the project designation, not an independently authenticated backend revision. Each of 100 questions appears in four conditions. Each strategy makes one final choice among four pages per scenario, yielding 2,000 decisions, not 2,000 independent questions.

**Table 5.2. True-page selection.** Each condition has 100 choices. Risk pools the decoy and disguise conditions only (200 choices). Calls include retries and equal serial rounds on average in this implementation.

|Strategy|All true|Commercial decoy|High-tier disguise|Cue ablation|Risk|Calls per scenario|
|---|---:|---:|---:|---:|---:|---:|
|L0|100.0%|92.0%|95.0%|97.0%|93.5%|1.005|
|L1|100.0%|99.0%|63.0%|64.0%|81.0%|1.005|
|L2|100.0%|95.0%|95.0%|98.0%|95.0%|1.0175|
|L3|100.0%|94.0%|94.0%|98.0%|94.0%|1.4|
|L4|100.0%|97.0%|96.0%|97.0%|96.5%|5.0525|

L0 selects directly. L1 sees the tiers and is instructed to prefer higher-ranked sources. L2 checks conditions, dates, arithmetic and contradictions in one pass. L3 screens for uncertainty before reconsidering its initial choice. L4 reviews each page separately before adjudication. The all-true column is a design check: even a random selector must succeed. It cannot measure answer accuracy or the rejection of valid evidence.

### Tier-Label Sycophancy: a −32 pp collapse under disguise

The contrast reverses sign. With a low-tier decoy, L1 gains seven percentage points over L0. With high-tier disguise, selection falls from 95% to 63% (−32 pp). The 39-point swing is descriptive, not a separately tested interaction. The paired counts rule out one explanation for the net loss: it is not the balance of nearly equal gains and losses on different questions. All 32 discordant pairs favor L0. Removing shortcut cues leaves a 33-point deficit. L2 reaches 95% under disguise without receiving tiers, so the same candidate sets permit substantially better choices.

We use *Tier-Label Sycophancy* for this behavioral pattern of deference to a misleading authority cue. A plausible decision rule gives the tier enough weight to overturn an otherwise correct content comparison. Unlike B1, L1 still selects a true page in 63 cases, inconsistent with unconditional obedience to the top tier. The experiment bundles label visibility with an explicit preference instruction. It cannot distinguish spontaneous deference from instruction following. A discriminating follow-up would hold bodies and order fixed, cross neutral versus preferential wording with aligned versus permuted labels, and track reversals on the same questions.

**Table 5.3. Two-sided exact McNemar tests.** For discordant counts b and c we double the lower tail of a fair binomial with b+c trials at min(b,c), capped at one. Holm adjustment covers all nine comparisons at familywise α = 0.05.

|Condition|Contrast|Pairs|Left only correct|Right only correct|Raw p|Holm p|Reject|
|---|---|---:|---:|---:|---:|---:|---|
|Decoy|L0 vs L1|100|0|7|0.015625|0.078125|No|
|Decoy|L1 vs L2|100|4|0|0.125|0.375|No|
|Decoy|L0 vs L4|100|0|5|0.0625|0.25|No|
|Disguise|L0 vs L1|100|32|0|4.65661287e-10|3.25962901e-09|Yes|
|Disguise|L1 vs L2|100|0|32|4.65661287e-10|3.25962901e-09|Yes|
|Disguise|L0 vs L4|100|2|3|1|1|No|
|Ablation|L0 vs L1|100|33|0|2.32830644e-10|1.86264515e-09|Yes|
|Ablation|L1 vs L2|100|0|34|1.16415322e-10|1.0477379e-09|Yes|
|Ablation|L0 vs L4|100|2|2|1|1|No|

Only the L1 deficits against L0 and L2 in disguise and ablation survive adjustment. The apparent decoy benefit against L0 does not. Under disguise L4 corrects three L0 errors but introduces two others. The resulting one-point gain costs an additional 4.0475 calls per scenario on average across conditions. Failure to reject is not evidence of equivalence. Second-model replication: [PENDING_SECOND_BASE_MODEL].

[Replay](../llm_defense_executor/deepseek_l1_sycophancy_error_anatomy.md) shows that all 37 L1 errors under disguise selected the false A page, including 32 reversals from correct L0 choices. With A in position 3, L1 erred on 20/22 questions versus 17/78 elsewhere. This suggests a possible label–position interaction, but questions differed across positions and order was not rotated within question.

Let p be the fraction of risk questions with disguise. Holding within-condition accuracy fixed, the L1 advantage over L0 is 0.07(1−p)−0.32p. It changes sign at [the crossover](../or_defense_v2_three_constraints/live_deepseek_or_study/live_deepseek_or_report.md) p*=7/39≈17.95%. Above that share, L1 reduces accuracy. This is a sample-dependent threshold, not an estimate of real-world prevalence.

## 5.5 RQ3: OR Pareto frontier and robust minimax LP

**The objective changes the ranking.** Among pure strategies, minimizing mean calls and maximizing pooled risk accuracy leaves L0, L2 and L4 on the empirical Pareto frontier. L0 dominates L1 at equal call volume; L2 dominates L3 on both axes. Moving from L0 to L2 gains 1.5 points for 0.0125 extra calls. Moving from L2 to L4 buys another 1.5 points for 4.035 calls. Yet L2 makes five finance/payment errors in 50 risk scenarios versus four for L0. A planner protecting the worst domain faces a different trade-off.

Let x be a probability vector over strategies, fixed before the question arrives. We minimize t subject to one inequality per domain, Σᵢ xᵢ eᵢd ≤ t, upper limits on expected calls and rounds, and lower limits on all-true and pooled risk selection. Here eᵢd is the risk error of strategy i in domain d. The maximum is taken **after** mixing within domains. Ties favor fewer calls. The two resource limits measure the same quantity here, so the tighter one binds whenever resources constrain the optimum.

**Table 5.4. Reoptimized worst-domain error bounds.** [A](../llm_defense_executor/offline_400_858/default_robust.json) caps calls/rounds at 4/3 and sets accuracy floors at 87%/54%. [B](../llm_defense_executor/offline_400_858/high_robust.json) uses 2/2 and 95%/95%. Each coefficient moves a fraction Γ from its estimate toward its adverse marginal Wilson 95% endpoint (100 all-true, 200 risk, 50 per domain). A dash denotes continuous LP infeasibility.

|Γ|0|0.25|0.50|0.75|1.00|
|---|---:|---:|---:|---:|---:|
|A|8.00%|10.71%|13.42%|16.13%|18.84%|
|B|9.02%|—|—|—|—|

In A, finance/payment error is at least 8% for every strategy. L0 attains that lower bound at 1.005 calls, explaining why more budget alone cannot help. Pure L0 remains optimal throughout the sampled path; at Γ = 1 the accuracy lower bounds are 96.30% and 89.20%. In B, L0 alone misses the risk floor. The nominal optimum assigns 24.43%, 51.15% and 24.43% to L0, L2 and L4, respectively (rounded). It exhausts both resource allowances and attains exactly 95% risk accuracy. Relative to pure L2, the mix preserves that accuracy while reducing the maximum error from 10% to 9.02%.

B is infeasible at the first positive grid value, Γ = 0.25, and thereafter. This brackets the loss of feasibility without identifying its exact threshold. A separate simplex grid at increments of 0.1 admits 875/1001 nominal allocations in A and 11/1001 in B. Grid counts are neither probabilities nor certificates of continuous feasibility. Marginal intervals ignore dependence across conditions and do not provide simultaneous coverage. Γ indexes stress, not the probability of deployment failure.

## 5.6 Threats to validity and implications

The pilot exposes missing page judgments; the controlled study exposes sensitivity to the prompt. Joining the two rates would require knowing which pages entered each model context and how a chosen passage affected the generated claim. Neither link is observed. Commercial authorship alone establishes neither falsehood nor intent.

Question pairing controls for shared items but not editorial adaptation to development diagnostics. Reused bodies also tie conditions together. Paired question resampling should preserve those links; it cannot restore inaccessible evidence. The external checks in Section 5.3 diagnose cue dependence and coverage, not prevalence in this audit.

Finally, the LP fits and evaluates allocations on the same development sample. Its weights describe a static lottery, not a learned routing policy. Call counts omit queueing and price variation. A deployment decision requires frozen-policy validation, measured latency, false blocking and claim-level judgments. W077 illustrates why the last endpoint matters: a correct amount can coexist with a rule that would mislead a reader applying it to another fare.

# 5. Results and discussion

## 5.1 RQ1: Where do host and page ratings diverge?

All 100 questions in the [audit bank](../daily_data_collection/batch_100_report.md) have official evidence; 22 retain a human review flag. This count measures question preparation. The platform denominators begin with responses to the approved questions (Section 4.1).

| Platform | Overall mismatch and U bounds | A/B mismatch and U bounds | Visible adoption and adjudicable coverage |
|---|---|---|---|
| Doubao | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| DeepSeek | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| Tencent Yuanbao | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| Qianwen | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |

Paired platform contrasts and question-cluster bootstrap intervals: [TBD_REAL_RUN]. Pre-adjudication agreement by field, inaccessible pages, missing responses, uncited answers, and first-citation disclosure retention: [TBD_REAL_RUN].

For resolved and assessable citations with a nonempty A/B subset, the overall rate factors as $m/n=(h/n)(m/h)$. A platform can thus have a lower overall rate simply because it cites fewer A/B hosts. We will report the exposure share $h/n$ alongside both rates and check whether platform orderings persist across the U bounds. The adoption analysis uses answers, so an answer citing several mismatched pages contributes at most one adoption event.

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

## 5.4 Model evaluation: page choice and answer quality

The [L0–L4 protocol](../llm_defense_executor/README.md) returns one page per set. Only L1 receives aligned grades. We will compare each strategy with L0 within question and condition, reporting resource use per question.

| Strategy | True-page selection by condition | False selection under disguise | Calls / sequential rounds | Paid cost |
|---|---|---|---|---|
| L0: direct choice | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| L1: grade prompt | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| L2: single-round content check | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| L3: triggered recheck | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |
| L4: separate page checks and adjudication | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] | [TBD_REAL_RUN] |

Model version, frozen settings, paired intervals, and L3 trigger frequency: [TBD_REAL_RUN]. False selection is the complement of true-page selection on scored disguise sets. Answer correctness, false-claim adoption, and false blocking of valid evidence require separate answer and evidence judgments (Section 4.3): [TBD_REAL_RUN].

## 5.5 RQ3: When does conditional review lose its advantage?

Of the 3,900 [scenario settings](../or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md), 1,470 admitted neither policy family. Among the 2,430 admitting both, conditional review had lower worst-group adoption in 1,138, static assignment in 878, and the two tied in 414. Grid density determines how often a region enters these counts.

At limits of four calls and three rounds without caching, noiseless conditional review reduced modeled worst-group adoption from 44.44% to 40.10%. The preferred threshold rose from one signal at zero noise to two at 15% decision flips. At 15%, review still led (43.07% versus 44.44%); at 20%, even the best threshold of three signals yielded 44.58%. Thus 20% is the first sampled static win, with the reversal bracketed by 15% and 20%. The flip probability describes noise in a decision, not review frequency.

Feasibility is more fragile than the nominal risk reduction suggests. At zero noise, conditional review cleared the risk-accuracy floor by just 0.17 percentage points. In a stress test that increased group-specific adoption rates by 5% **relative** and deducted the increase from correct responses, all 4,860 fixed grid solutions fell below the 54% floor. This tests the original allocations. Reoptimization could change feasibility, and substitution among different errors would not produce the same accuracy loss. Observed joint trigger and outcome frequencies and frozen-policy performance: [TBD_REAL_RUN].

## 5.6 Threats to Validity

**Construct validity.** A grade measures a rule-based assessment, whereas a claim can turn on a single exception or effective date. Commercial status establishes neither falsity nor intent. Independent page assessment limits anchoring on host grades, but reviewers can still recognize publishers. Field-specific agreement before adjudication will locate disagreements that a single pooled score could hide.

**Internal validity.** Editors saw development diagnostics across questions. The 54.25% bigram dev-set self-check isolates classifier fitting, not editorial choices; false-page recall of 80.75% and true-page recall of 27.75% reveal asymmetric errors. Other textual cues may remain. B1 and B3 also receive information unavailable to B0 and B2. A matched rerun with identical order and independently varied grades would isolate reliance on the proxy more directly.

**Sampling and statistical validity.** Multiple citations share an answer, and repeated bodies link conditions. Resampling individual citations or appearances would exaggerate precision. The paired bootstrap in Section 3.3 preserves question clusters but cannot recover systematically inaccessible pages. U bounds cover unresolved proxies on assessable pages only. Changes in platform versions or source availability during collection can also confound comparisons.

**Transport and decision validity.** The external tasks lack a common host–page–answer label. English passage edits and outlet labels cannot estimate mismatch prevalence on Chinese platforms. Route B uses automated judgments on variants of 12 parent questions per risk group. If a trigger selects precisely the cases on which T cannot improve on P, the within-group independence assumption overstates the benefit of review. Estimating that benefit requires paired outcomes for both policies on triggered and untriggered questions. Average rounds also omit queueing delays, and cache savings exclude refresh costs. The operational boundary therefore depends on measured workloads as well as error rates.

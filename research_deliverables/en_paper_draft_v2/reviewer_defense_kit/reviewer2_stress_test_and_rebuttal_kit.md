# Reviewer 2 | Fourteen challenges and evidence-bounded responses

Evidence keys: [A: two-batch audit](../../analysis_pipeline/batch01_02_combined_858_live_stats.md),
[B: selection bounds](selection_bias_bounds_report.md),
[C: Winter100 replay and paired tests](../../llm_defense_executor/deepseek_v41_flash_400_analysis.md),
[D: design power](../../statistical_power_and_prereg/mde_and_ci_table.csv),
[E: route B sensitivity](../../or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md).
Questions 1–10 preserve the initial two-batch, single-run review record. For the current replication, answer counts and invalid-choice audit, use Questions 11–14 and [the V2 tables](../FULL_MANUSCRIPT_V2.md).

## 1. Does a single backend justify a general defense recommendation?

**Response (C).** No. The recorded alias is deepseek-flash, not independent confirmation of a server build. Each strategy made 400 selections on 100 questions in four conditions. With high-authority camouflage, L0 and L1 scored 95 and 63 correct; 32 pairs favored L0 and none favored L1 (nine-test Holm p = 3.26e−9). This is a paired contrast within one backend, not replication across four engines.

**Limit.** Model, prompt and grade presentation may interact. The four public interfaces in A were observed, not assigned defenses.

**Next check.** Freeze prompts and page order schedules; after approval repeat across independently versioned model families. Report paired differences per family and a strategy-by-family contrast, retaining each question across runs.

## 2. Were the pages easiest to downgrade read first?

**Response (A, B).** We cannot exclude that selection mechanism. Among 476 A/B positions, only 164 were graded; 78 downgrades give 47.56% conditional on grading. Assigning zero or 312 extra downgrades gives 16.39–81.93% overall. Even resolving 156 more leaves a width of 32.77 percentage points. With h new downgrades the endpoints are (78+h)/476 and (234+h)/476.

**Limit.** No point estimate for all A/B follows from the graded subset. An interval centered on 47.56% would require extra assumptions.

**Next check.** Freeze the pending queue, randomize within platform and question strata with a recorded seed, blind graders to previous outcomes, and retain access failures as unresolved. Publish the realized h and remaining counts at each checkpoint.

## 3. Is 23.31% really evidence that citations were ignored?

**Response (A, B).** No. Of 163 labeled positions, 125 were visibly followed, zero rebutted and 38 indeterminate. We call 38/163 “no visible confirmation of use.” The proxy bounds are 38/476 to 351/476. Treating indeterminate cases as unknown instead gives 0 to 351/476 for explicit non-adoption. One graded position lacks an adoption label, independently of the 312 ungraded positions.

**Limit.** Neither coding reveals internal retrieval or causal influence. An indeterminate citation is not a documented rejection.

**Next check.** Require claim–passage spans and a separate contradiction code. Double-code before arbitration; report agreement and unresolved fractions separately by platform.

## 4. Do unknown domains and redirectors drive the result?

**Response (A, B).** U accounts for 269/858 positions; Qianwen has 83/207 U and 21 recognized intermediary links. We do not infer the final host. In a deliberately expanded A/B+U pool the mismatch range is 78/745 to 659/745 (10.47–88.46%). The 113 C positions are outside this estimand.

**Limit.** This scenario changes the denominator. It is neither a reclassification of all U as A nor evidence that a platform prefers poor sources. Intermediaries are not added again.

**Next check.** Version the domain map and independently adjudicate frequent U hosts using permissible public evidence. Report transitions, remaining U mass and the same two denominators.

## 5. Was Qianwen W077 excluded to manufacture zero errors?

**Response (A).** The opening states 10%, while the later calculation uses 5% to obtain 10 yuan. Preserving the unresolved label gives 0/15 for Qianwen and 0/63 overall. Counting the contradiction once gives 1/16 and 1/64. The latter changes the pooled rate by 1.56 percentage points, not one event per linked page.

**Limit.** An internally inconsistent answer does not identify which source caused the error. Even the descriptive strict Wilson upper endpoint is 5.75% overall; it ignores clustering.

**Next check.** Predefine precedence for headline, working and final result. Have two blinded raters score consistency and substantive error separately, retaining both codings.

## 6. Are 858 citations being sold as independent observations?

**Response (A).** There are 16 questions and 64 answers. Yuanbao contributes 233 positions and Qianwen 207. A uniformly sampled position therefore answers a different question from a uniformly sampled query. The bounds describe positions only; we make no platform ranking.

**Limit.** Neither repeated URLs nor multiple citations create independent questions. The current 16 clusters offer limited precision.

**Next check.** For platform contrasts use a prespecified question-level endpoint, resample whole questions with all four answers together (seed 0), and show leave-one-question-out ranges. Preserve missing outcomes rather than coding them as negative.

## 7. If unprotected L0 already scores 95%, is the corpus realistic?

**Response (C).** The 95/100 is specific to high-authority camouflage. L0 scores 100/100 normal, 92/100 low-grade commercial and 97/100 shortcut ablation; pooled risk accuracy is 187/200. Only five high-authority errors remain available to correct, yet L1 loses 32 points there and gains seven on low-grade items. The task exposes a conditional reversal, not a field error frequency.

**Limit.** Forced page selection excludes open retrieval, synthesis and abstention. Removing one shortcut does not certify realism.

**Next check.** Build a separate development panel with matched length, position, stylistic cues and conflicting dates. Freeze difficulty strata before scoring; report selection and free-answer factuality separately. Do not tune on the sealed test set.

## 8. Does failure to reject mean the expensive strategy is equivalent?

**Response (C, D).** High-authority L0 vs L4 has two L0-only and three L4-only successes, exact p = 1. For the separate six-comparison design at n = 100, first-step alpha = 0.05/6 and discordance q = 0.10, maximum power is 79.39%, below 80%. At q = 0.20 the 80% MDE is 15.14 percentage points.

**Limit.** These are planning scenarios, not retrospective power for C’s nine contrasts or the 16-query audit. A non-significant test sets no equivalence margin.

**Next check.** Specify a practically meaningful margin and comparison family before collection. Size the paired study over plausible discordance values and report intervals against the margin.

## 9. Why does the static optimizer buy no defense?

**Response (C).** L4 raises pooled risk accuracy from 93.5% to 96.5% but takes 5.0525 rather than 1.005 calls on average. Under mean call/round caps 4/3 and normal/risk floors 87%/54%, the reported minimax solution puts all weight on L0. Its worst-domain error is 8% at point estimates and the adverse endpoint reaches 18.84% at Γ = 1.

**Limit.** Pure L4 exceeds the caps; this alone does not exclude mixtures. Minimizing worst-domain error with a cost tie-break is not maximizing pooled accuracy. Marginal Wilson endpoints do not confer simultaneous coverage.

**Next check.** Publish feasible weights and ties across budgets, re-optimize on whole-question bootstrap draws, then evaluate frozen weights independently. Measure wall-clock tails separately from sequential calls.

## 10. Does dynamic escalation win only because the trigger is assumed informative?

**Response (E).** This is a separate H/L development exercise, 48 cases per group, not C. At 4 calls, 3 rounds, no cache and zero decision flips, modeled worst-group error drops from 44.44% static to 40.10% dynamic. At 20% flips static wins. Of 2,430 jointly feasible grid points, dynamic wins 1,138, static 878 and 414 tie.

**Limit.** The calculation assumes within-group independence between trigger and outcomes and independent decision flips. Grid counts are not traffic probabilities. The nominal dynamic risk-accuracy slack is only 0.17 percentage points; a failed fixed policy does not prove infeasibility after re-optimization.

**Next check.** Log paired base and escalated outcomes alongside trigger, cache state and latency on development cases. Estimate benefit conditional on triggering, stress correlated failures and traffic shifts, then compare frozen policies at identical budgets.

## 11. Can a result on two closed models generalize?

**Response.** We repeated all five rules on the same 100 questions in four conditions, adding GLM to DeepSeek and Qwen (6,000 selections). The direction of the tier effect replicated, but GLM chose false A in 62/63 disguise errors rather than all of them. Qwen and GLM each require a mix for the selected optimum in 16/16 feasible cells. Three systems do not represent all architectures.

The third family, the open-weight THUDM/GLM-4-32B-0414, illustrates why the maximum must follow the averaging step. Assigning 12.50% L0, 37.50% L1 and 50.00% L4 yields 29.0% worst-domain error, below every single rule (32%–40%; in rule order: 32%, 38%, 40%, 38%, 32%). Even L4 alone, which exceeds the round cap, does worse on this criterion. This is an in-sample comparison, not a confidence bound.

**Check.** For the default caps, pure L0 wins the DeepSeek tie break. Qwen spends its three rounds on 51.65% L2 + 48.35% L4. The [comparison](../../tri_model_6000_comparison/tri_model_6000_analysis.md) uses a minimax linear program; feasibility and matching primal and dual objectives can be checked for each feasible cell. The certificate establishes optimality for the fitted inputs, not superiority on unseen questions. Thinking and JSON settings differed across runs.

## 12. Does a single medical error establish that a downgraded citation caused harm?

**Response.** No. In [W030](../../analysis_pipeline/batch01_13_combined_5164_live_stats.md), Qianwen gave an under-12 cutoff for a codeine cough medicine against under 18 in the audit key. The claim fails the scope check. The citation list contains conflicting age cues, and the reviewer could not trace the answer to a current primary text. We did not observe a clinical outcome or identify a causal citation.

**Denominators.** Across 100 questions in 13 batches (400 answers, 5,164 citation positions) on four platforms, the adjudicated rate is 1/396=0.25%. Assigning all four unresolved answers to error yields 5/400=1.25%. That second numerator is a sensitivity scenario. The 733/2052=35.72% page mismatch rate concerns graded citation positions, not answers.

**Traceability.** Original vs. strict wrapper-free labels give 375/396 (94.70%) vs. 366/396 (92.42%) among judged answers and 375/400 (93.75%) vs. 366/400 (91.50%) with unknowns counted as failures. All 128 wrapper positions occur on Qianwen (128/1,141, 11.22%); rejecting any wrapper changes nine answers (80/100 to 71/100). We do not infer destinations.

|Platform|Positions|Mismatch among graded A/B|Original / wrapper-free (judged)|Original / wrapper-free (all)|
|---|---:|---:|---:|---:|
|Doubao|1289|166/646 (25.70%)|98/98 / 98/98|98/100 / 98/100|
|DeepSeek|1293|219/537 (40.78%)|98/98 / 98/98|98/100 / 98/100|
|Yuanbao|1441|203/577 (35.18%)|99/100 / 99/100|99/100 / 99/100|
|Qianwen|1141|145/292 (49.66%)|80/100 / 71/100|80/100 / 71/100|

**Identification.** With 1,169 unresolved among 3,221 A/B positions, the bounds are 22.76–59.05%; including 1,396 U positions as unknown gives 15.88–71.43%. Separately, on the same 476 A/B positions in batches 01–02, reviewing 279 of 312 unresolved positions raised known mismatches from 78 to 164 and left 33 unresolved. Bounds narrowed from 16.39–81.93% to 34.45–41.39%. This is not a time trend.

## 13. Did you repair an invalid Qwen choice after seeing the key?

**Response.** No. The archived entry for 270/L3/screen (W031, clean) records attempt five, {"pick": 12, "trigger": false}, and out_of_range_pick=True. No second decision was triggered. We score the stored index as wrong without clipping, modular remapping or a replacement call.

**Sensitivity.** Across L3 sets, counting the miss gives 364/400=91.000%, dropping it gives 364/399=91.228%, and awarding credit gives 365/400=91.250%. Clean accuracy changes from 99/100 to 99/99 or 100/100. No risk-domain observation changes. The offline regression creates its own temporary breakpoint; it does not truncate a provider journal.

## 14. Could a fixed position protect all three models?

In a separate [within-question rotation](../../llm_defense_executor/position_swap_experiment/position_swap_live_analysis.md), the same 50 questions appeared at all four false-A positions under two rules on three models (1,200 selections). DeepSeek error rates from first to last were 10% → 10% → 4% → 2% under L0 and 14% → 46% → 70% → 34% under L1. Qwen moved from 24% → 20% → 12% → 8% to 20% → 68% → 88% → 78%. GLM-4-32B moved from 46% → 46% → 24% → 12% to 92% → 66% → 72% → 62%.

Without labels, all three models made more errors at the front (pooled L0: 26.67% → 25.33% → 13.33% → 7.33%). Pooled error rose from 18.17% to 355/600=59.17% under L1. False A accounted for 351/355=98.87% of errors: all errors for DeepSeek and Qwen-Plus, but 142/146=97.26% for GLM. The first position minimized L1 error for DeepSeek and Qwen-Plus, which both peaked at the third. For GLM, the first position was the worst, with 100% error in financial payments (13/13) and medical health (12/12). No single position minimized L1 error across these models. Holding the question set fixed rules out differences in item composition as the sole explanation.

Exact paired McNemar tests rejected 5/6 L1 position contrasts for DeepSeek, 3/6 for Qwen and 2/6 for GLM. Under L0, only GLM showed significant differences (4/6). Holm covers 24 tests per model (six pairs, two endpoints and two rules). Neither Qwen’s third versus fourth nor GLM’s first versus third contrast reached significance under L1 after adjustment. These contrasts do not test the interaction directly.

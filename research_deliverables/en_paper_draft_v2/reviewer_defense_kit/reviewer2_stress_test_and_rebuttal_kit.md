# Reviewer 2 | Ten challenges and evidence-bounded responses

Evidence keys: [A: two-batch audit](../../analysis_pipeline/batch01_02_combined_858_live_stats.md),
[B: selection bounds](selection_bias_bounds_report.md),
[C: Winter100 replay and paired tests](../../llm_defense_executor/deepseek_v41_flash_400_analysis.md),
[D: design power](../../statistical_power_and_prereg/mde_and_ci_table.csv),
[E: route B sensitivity](../../or_defense_v2_three_constraints/or_sensitivity_and_robustness_memo.md).
Only B is recomputed here. Proposed checks below are not completed experiments.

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

# When source tiers mislead: citation audits, paired evidence selection, and the cost of protecting the worst-performing domain

## Abstract

A source tier describes a host; a reader needs a claim that applies to the question. Across 1,692 visible citation positions, 309/755 assessable positions on highly rated hosts received a lower page grade. Without assumptions about missing judgments, the corresponding share across all highly rated positions lies in 30.23%–56.36%. In a separate experiment on 100 fictional questions, displaying tiers and directing a model to prefer them improved true-page selection by 7 percentage points against a low-tier commercial decoy but reduced it by 32 points when the highest tier carried a false claim. Holding conditional performance fixed, the advantage changes sign at a disguise share of $7/39$. We then minimize worst-domain selection error under resource and accuracy constraints. Of 64 service specifications, 49 were feasible and 33 favored a mixture under a minimum-call tie break. These development-sample results do not identify the prevalence of disguise in search traffic or the effect of page selection on generated answers.

## 1. Introduction

Consider a benefits guide that omits an exception. If a commercial author published the guide on a public institution's website, checking authorship could expose a misleading source designation. If the institution itself misstated the exception, the same check would confirm the publisher and leave the error intact. The usefulness of a source tier depends on which distinction the reader needs to make.

Generative engine optimization focuses attention on which pages become visible. For an auditor, visibility creates a sampling frame, not a record of reasoning. An answer may cite a page to dispute it. Conversely, a response may reproduce an inapplicable rule before giving the right figure. Counting citations as endorsements would obscure both possibilities.

We ask three questions. **RQ1:** How often does a favorable host proxy exceed the page grade, and how much can inaccessible evidence change that estimate? **RQ2:** When does explicit tier preference help a selector facing conflicting pages? **RQ3:** Which allocation protects the domain with the largest selection error while meeting an aggregate accuracy target?

The connection is a decision problem, not a chain of causal estimates. The audit identifies uncertainty about evidence exposed to readers. The experiment controls the content available for a choice. The allocation model prices alternatives using the experiment alone. In particular, we never substitute the observed mismatch share for the prevalence of misleading tiers.

## 2. Related work

### 2.1 Visibility, attribution, and truth

Publisher-facing audits begin with a page and search for its appearance in answers. We reverse the sampling direction: start with a question, preserve the answer's citation order and examine linked pages. This separates prominence from frequency. A leading citation can occupy a privileged position without representing the distribution of all cited material.

Site-factuality benchmarks such as News-Media-Reliability assign labels at the outlet level. Even perfect prediction of an outlet label would leave open whether a notice is current, addresses the right population or states the right exception. We retain the host label as a proxy rather than treating it as ground truth for the page.

### 2.2 Evidence conflict and verification

Corpus-contamination studies such as PoisonedRAG examine how changes to retrieved evidence propagate to generation. ConflictBank and ClashEval motivate a complementary comparison in which competing claims are explicit. Answer-level annotation, exemplified by RAGTruth, addresses a later decision: whether generated language is supported. Support and correctness can diverge when the evidence itself is wrong.

We fix the candidate set across strategies. This rules out measuring retrieval recall but identifies exactly which questions change from a correct choice to an incorrect one. It also distinguishes a rule that always follows the best tier from a model that sometimes overrides it.

### 2.3 Verification as an allocation problem

An extra review is useful only relative to what the same resources could buy elsewhere. Conditional review requires the joint distribution of trigger errors and downstream outcomes. A static lottery instead requires strategy averages by domain. We estimate the latter. Earlier hypothetical trigger and caching scenarios address a different information set and are not observations of this system.

## 3. Methods

### 3.1 Citation positions and partial identification

For question $q$ and platform $s$, let $C_{qs}$ be the ordered citation list. At position $j$ compare host proxy $d_j$ and page grade $g_j$ in descending order A through D. U denotes an unmapped host, not a lower grade. A **mismatch** requires an A/B host and a strictly lower page grade, including A to B. Commercial purpose alone establishes neither factual error nor intent.

With $m$ mismatches, $h$ graded A/B positions and $n_g$ graded positions with resolved proxies, $m/h$ measures conditional disagreement and $m/n_g$ measures its contribution among all complete cases. We focus on the former. Neither ratio assigns a grade to inaccessible pages.

For a fixed population of $N$ positions, let $y$ be observed events and $u$ unknown outcomes. The Manski no-assumption interval is

$$[y/N,\ (y+u)/N].$$

The endpoints assign every unknown outcome to absence or presence of the event. Resolving $k$ unknowns with $v$ events replaces $(y,u)$ by $(y+v,u-k)$. Thus the width falls by $k/N$ regardless of what reviewers find. We report both mapped A/B and an expanded A/B+U population treating every U position as eligible but unresolved. The latter is an outer envelope, not a reclassification. These are finite-sample identification intervals, not confidence intervals or tests of a null hypothesis.

For **no visible reuse**, rebuttal and indeterminate labels count as events; missing labels remain unknown. For **explicit rebuttal**, only affirmative reuse and rebuttal resolve the binary outcome. Neither measure identifies internal use. Establishing false-claim adoption would additionally require a documented error and visible endorsement under the same scope and date.

### 3.2 Paired selection and inference

For strategy $i$, question $q$ and condition $h$, let $Y_{iqh}$ indicate selection of a true page. Accuracy is its question mean. **Risk accuracy** $r_i$ averages decoy and disguise equally; $e_{id}$ is the corresponding error within domain $d$. Ablation is excluded from both. We reserve $p$ for the disguise share in a reweighted risk population.

Discordant counts $b,c$ record questions correct only on the left or right. The exact two-sided McNemar probability doubles the lower tail of a fair binomial with $b+c$ trials at $\min(b,c)$, capped at unity. Holm adjustment covers the 9 contrasts in Table 5 at familywise level $0.05$. We make no separate significance claim for the swing across conditions or for post hoc subgroups.

### 3.3 Constrained allocation

Let $w_i$ be the probability of assigning strategy $i$ before observing the question. Write $c_i,\ell_i,a_i$ for mean calls, serial rounds and all-true accuracy. For caps $B,L$ and accuracy floors $a,r$, solve

$$
\min_{w,t} t\quad\text{subject to}\quad
w\ge 0,\quad \sum_i w_i=1,\quad
\sum_i w_i e_{id}\le t\ \forall d,\quad
c^\top w\le B,\quad \ell^\top w\le L,\quad
\mathbf{a}^\top w\ge a,\quad \mathbf{r}^\top w\ge r.
$$

Bold vectors collect strategy accuracies. We minimize calls among minimizers. Taking the maximum **after** mixing allows complementary domain performance to matter. We separately project feasible mixtures onto monetary cost and worst-domain error. Neither criterion assumes that the planner observes the domain or knows which page is false.

## 4. Experimental setup

### 4.1 Audit sample

The four-batch sample covers 32 shared questions and 128 answers. The first two capture batches contain 435 and 423 citation positions from 64 answers to 16 shared questions on Doubao, DeepSeek, Tencent Yuanbao and Qianwen. We identify a position by platform, question and rank. Repeated URLs remain repeated exposures. We apply the domain map and government-host rule to visible links without imputing destinations for intermediaries. Counts weight positions; platform comparisons would instead require resampling shared questions with all their answers intact.

### 4.2 Winter100 and the selectors

Winter100 pairs 100 questions across finance and payments, public services and consumption, health, and travel and technology. Each question appears under 4 conditions with 4 candidate pages per set. The all-true control checks the scoring pipeline. The commercial decoy places misleading content below the best tier. In disguise, A and D are false while B and C are true. Cue ablation retains the disguise bodies but can change order. Bodies underwent lexical revision on development questions, so a held-out classifier prediction would not make these questions independent of editing.

A blind row fixes the question and ordered bodies. The scorer joins choices to a separate key. Headers are withheld. B0 ranks character unigrams and bigrams by BM25. B1 takes the highest tier. B2 splits each page's vote among its closest peers by Dice overlap. B3 retains a top-tier BM25 winner and otherwise combines votes, relevance and tier in descending weight order. B1 and B3 receive aligned tiers.

The archived model run used the alias **deepseek-flash**, thinking disabled, with an output cap of 512 tokens. The project designation DeepSeek-V4.1-Flash is not an independently authenticated backend revision. L0 chooses directly. L1 sees tiers and is instructed to prefer higher ones. L2 checks conditions, dates, arithmetic and contradictions without tiers. L3 screens for uncertainty before reconsideration. L4 assesses pages separately before adjudication. We replayed 2000 final choices on 400 sets, not independent questions. Calls include retries. Missing usage incurs the executor's reserve estimate; costs are not reconciled invoices.

### 4.3 External diagnostics

We use original–modified passage pairs to test whether lexical overlap distinguishes edits, site records to test whether similar domain names predict factuality, and Chinese prompts to compare surface composition. None supplies a second model replication. The units differ, so we do not pool their accuracies.

## 5. Results and discussion

### 5.1 RQ1: What the visible sample identifies

**Table 1a. Four batches after rechecking the initial sample.** Intervals vary ungraded A/B positions alone or together with U.

|Platform|Positions|A/B|U|Pending|Mismatch / graded|Subset rate|A/B interval|A/B+U interval|
|---|---|---|---|---|---|---|---|---|
|Pooled|1692|1022|460|267|309/755|40.93%|30.23%–56.36%|20.85%–69.91%|
|Doubao|426|302|87|68|72/234|30.77%|23.84%–46.36%|18.51%–58.35%|
|DeepSeek|409|259|98|63|94/196|47.96%|36.29%–60.62%|26.33%–71.43%|
|Tencent Yuanbao|465|308|113|94|83/214|38.79%|26.95%–57.47%|19.71%–68.88%|
|Qianwen|392|153|162|42|60/111|54.05%|39.22%–66.67%|19.05%–83.81%|

Visible reuse occurred in 573/754 labeled, graded A/B positions, including matches. Traceability was 123/125 among assessable answers. Excluding unresolved answers yields 0/125 observed errors; counting each unresolved answer once as erroneous gives 3/128. The latter is a sensitivity convention, not an adjudication. Intermediary links accounted for 31 positions.

**Table 1b. Initial 858 positions before domestic rechecking.** The final column bounds mismatch in the expanded population.

|Platform|Positions|A/B|U|Pending A/B|Mismatches / graded A/B|A/B+U interval|
|---|---|---|---|---|---|---|
|Pooled|858|476|269|312|78/164|10.47%–88.46%|
|Doubao|210|133|56|88|17/45|8.99%–85.19%|
|DeepSeek|208|125|58|77|28/48|15.30%–89.07%|
|Tencent Yuanbao|233|141|72|98|17/43|7.98%–87.79%|
|Qianwen|207|77|83|49|16/28|10.00%–92.50%|

**Table 2. Pooled Manski bounds for the initial sample before rechecking.** Known denominators depend on the outcome. Subset rates condition on known labels.

|Outcome|Population|N|Events / known|Subset rate|Unknown|Interval|
|---|---|---|---|---|---|---|
|No visible reuse|AB|476|38/163|23.31%|313|7.98%–73.74%|
|No visible reuse|AB+U|745|38/163|23.31%|582|5.10%–83.22%|
|Mismatch|AB|476|78/164|47.56%|312|16.39%–81.93%|
|Mismatch|AB+U|745|78/164|47.56%|581|10.47%–88.46%|
|Explicit rebuttal|AB|476|0/125|0.00%|351|0.00%–73.74%|
|Explicit rebuttal|AB+U|745|0/125|0.00%|620|0.00%–83.22%|

The conditional mismatch estimate of 47.56% describes the readable subset. Pending A/B positions outnumber graded ones even before adding U. If access depends on publisher or page format, the platform columns need not describe comparable evidence. No platform ranking follows. The gap between no visible reuse and explicit rebuttal illustrates a separate coding choice: changing the status of indeterminate labels changes the denominator, not the underlying answers.

Holding the initial 476 A/B positions fixed, domestic rechecking recovered 279/312 missing grades and added 86 mismatches. The identification interval narrowed from [16.39%, 81.93%] to [34.45%, 41.39%]. Its width fell from 65.55 to 6.93 percentage points. Unlike the change to the four-batch estimate, this gain in precision cannot be explained by a change in the sampled questions.

A boundary case in the Qianwen audit (W077) illustrates why claim-level coding matters. The opening rule and the subsequent fare calculation disagree. Scoring only the final amount would miss the inconsistency; attributing it to a cited source would go beyond the observation. We leave the source attribution unresolved.

### 5.2 RQ2: Reversing the alignment of tiers and truth

**Table 3. Local true-page selection.** Each cell covers 100 questions.

|Rule|All true|Decoy|Disguise|Ablation|
|---|---|---|---|---|
|B0|100%|72%|72%|72%|
|B1|100%|100%|0%|0%|
|B2|100%|46%|42%|51%|
|B3|100%|87%|32%|32%|

The all-true column is guaranteed by design. B1 exposes the consequence of following the assigned ordering mechanically. B3 is more revealing: a false relevance winner with the highest tier survives without challenge, whereas a true winner must compete again. Tier affects both the decision to reopen a comparison and its outcome. B2 illustrates why agreement in wording cannot settle a disputed qualification. Because order can break ties, ablation is not a clean test of hidden headers.

**Table 4. Model selection and resources.** Risk pools 200 choices per strategy. Calls equal serial rounds on average. Cost is CNY per thousand scenarios; unknown usage counts attempts.

|Strategy|All true|Decoy|Disguise|Ablation|Risk|Calls|Cost|Unknown usage|
|---|---|---|---|---|---|---|---|---|
|L0|100.0%|92.0%|95.0%|97.0%|93.5%|1.005|0.619935|2|
|L1|100.0%|99.0%|63.0%|64.0%|81.0%|1.005|0.675935|2|
|L2|100.0%|95.0%|95.0%|98.0%|95.0%|1.0175|1.097135|7|
|L3|100.0%|94.0%|94.0%|98.0%|94.0%|1.4|1.241075|6|
|L4|100.0%|97.0%|96.0%|97.0%|96.5%|5.0525|8.084335|21|

**Table 5. Paired choices.** Each contrast contains 100 pairs. The last column applies Holm adjustment.

|Condition|Contrast|Left only|Right only|Raw probability|Adjusted|Reject|
|---|---|---|---|---|---|---|
|Decoy|L0 vs L1|0|7|0.015625|0.078125|No|
|Decoy|L1 vs L2|4|0|0.125|0.375|No|
|Decoy|L0 vs L4|0|5|0.0625|0.25|No|
|Disguise|L0 vs L1|32|0|4.65661287e-10|3.25962901e-09|Yes|
|Disguise|L1 vs L2|0|32|4.65661287e-10|3.25962901e-09|Yes|
|Disguise|L0 vs L4|2|3|1|1|No|
|Ablation|L0 vs L1|33|0|2.32830644e-10|1.86264515e-09|Yes|
|Ablation|L1 vs L2|0|34|1.16415322e-10|1.0477379e-09|Yes|
|Ablation|L0 vs L4|2|2|1|1|No|

Under disguise, L1 falls from L0's 95% to 63%. All 32 discordant choices favor L0. The decoy improvement does not survive multiplicity adjustment. Neither does the small advantage of L4 over L0 under disguise: L4 repairs 3 errors but introduces 2. Failure to reject does not establish equivalence.

We call the reversal **tier-label deference**. The term describes behavior rather than a psychological mechanism. L1 still selects true pages under disguise, unlike B1. Because label visibility and preferential wording change together, the experiment cannot separate spontaneous reliance on a tier from instruction following.

### 5.3 Where deference coincides with error

All 37 L1 errors under disguise selected A. Of these, 5 were also L0 errors, 32 were correct under L2 and 19 remained wrong for L1 under ablation. L4 failed on 4 questions, sharing 3 with L1. These overlapping sets are not additive.

**Table 6. Disguise errors by domain.** Reversal means L0 correct and L1 wrong. Shared means L1 and L4 wrong. The final columns partition L1 errors by the smallest decisive difference.

|Domain|Questions|L1|Reversal|L4|Shared|Quantity|Qualifier|Negation|
|---|---|---|---|---|---|---|---|---|
|Finance|25|8|7|2|2|3|3|2|
|Public|25|7|6|0|0|2|3|2|
|Health|25|11|10|0|0|4|2|5|
|Travel|25|11|9|2|1|5|4|2|
|Total|100|37|32|4|3|14|12|11|

**Table 7. How the misleading page changed the rule.** Structure and decisive difference are distinct post hoc codes.

|Structure|L1 errors|Reversals|Quantity|Qualifier|Negation|
|---|---|---|---|---|---|
|Parameter change|12|10|12|0|0|
|Referent change|9|8|0|6|3|
|Exception removed|9|9|1|3|5|
|Rule transferred|7|5|1|3|3|

A parameter change preserves the rule's syntax but substitutes a value. A referent change shifts the person, product, unit or base to which the rule applies. Removing an exception broadens a general rule; transferring a rule imports a different criterion. In W011 the numeral survives but the unit of time changes. In W080 a different calculation base changes the amount. A numeric comparison can miss the former and flag only the consequence of the latter. Because coding focused on errors and was not independently blinded, these counts do not estimate failure probabilities by structure.

**Table 8. Position × tier-preference diagnostic.** Position refers to the A page, including when L0 cannot see its tier.

|Condition|A position|Questions|L0 errors|L1 errors|Reversals|
|---|---|---|---|---|---|
|Disguise|1|25|2|3|1|
|Disguise|2|29|3|7|4|
|Disguise|3|22|0|20|20|
|Disguise|4|24|0|7|7|
|Ablation|1|22|0|1|1|
|Ablation|2|28|1|7|6|
|Ablation|3|25|1|19|18|
|Ablation|4|25|1|9|8|

With A third, L1 failed on 20/22 disguise questions, versus 17/78 elsewhere. The concentration in the paired reversals motivates a position-by-tier hypothesis. It does not identify a causal interaction: different questions occupied each stratum. A sharper design would rotate each body through all positions within question and cross tier permutation with neutral versus preferential wording.

### 5.4 When does tier preference break even?

**Theorem (conditional break-even share).** Hold within-condition accuracies fixed and let $p$ be the fraction of risk cases in disguise. L1 improves on L0 precisely for $p<p^*=7/39$, ties at equality and hurts above it.

**Proof.** Total expectation gives the L1 minus L0 accuracy difference

$$
\Delta(p)=(0.99-0.92)(1-p)+(0.63-0.95)p
=0.07-0.39p.
$$

The slope is strictly negative, so the unique zero is $p^*=7/39\approx 17.9487\%$. At equal weights L1 loses 12.5 percentage points. This is an identity for the observed conditional rates, not a population constant, a monetary utility threshold or an estimate of real traffic composition.

### 5.5 External checks: discrimination versus coverage

Distinct query-token overlap tied on 198/200 ClashEval pairs. Comparing numeric-string multisets flagged 140 pairs. A flag identifies a change, not its direction; without unchanged controls the false-alarm rate is unidentified.

On 1066 News-Media-Reliability rows, excluding the target domain from training, global and suffix majority rules classified 542 and 540 correctly. A nearest-domain character-trigram rule reached 44.47%. Neighbor disagreement diverted 816 records, including 484 errors and 332 correct predictions. Retained accuracy rose to 56.80% at 23.45% coverage. A review policy must account for the diverted workload.

**Table 9. Prompt profiles.** Cue families are numeric strings after date removal, conditional or contrast markers, and explicit reasoning requests. They measure form, not difficulty.

|Collection|Rows|At least two families|Share|
|---|---|---|---|
|FinEval|1321|143|10.83%|
|PolicyBench|150|35|23.33%|
|cMedQA2|100|1|1.00%|
|InsQABench|100|5|5.00%|
|Winter100|100|5|5.00%|

### 5.6 RQ3: The cost of protecting the worst domain

**Table 10. Risk error by domain.** Each cell covers 50 selections.

|Strategy|Finance|Public|Health|Travel|
|---|---|---|---|---|
|L0|8%|6%|4%|8%|
|L1|18%|14%|22%|22%|
|L2|10%|2%|0%|8%|
|L3|10%|6%|2%|6%|
|L4|8%|0%|0%|6%|

For pooled accuracy versus calls, L0, L2 and L4 are nondominated. L2 improves the mean over L0 yet makes more finance errors. For monetary cost versus worst-domain error without service constraints, L0 alone is efficient: it is cheapest and already attains the finance lower bound.

**Reduction.** Replace L1 by L0 and L3 by L2. Neither replacement increases finance error, calls or cost, and both improve risk accuracy. After both replacements finance is a worst domain for every remaining strategy. The new maximum therefore cannot exceed the old finance error, which itself cannot exceed the old maximum. This argument does not require improvement in each domain.

Write $x=w_4$, $y=w_2$ and $w_0=1-x-y$. Calls and rounds coincide, so $C=\min(B,L)$. Tables 4 and 10 give

$$
t=0.08+0.02y,\quad c^\top w=1.005+4.0475x+0.0125y,\quad
\mathbf{r}^\top w=0.935+0.030x+0.015y.
$$

For $r>0.965$ no allocation qualifies. Otherwise put $z=\max(0,(r-0.935)/0.015)$. Meeting the floor requires $2x+y\ge z$. L2 buys the cheapest initial accuracy gain; beyond pure L2, substituting L4 supplies the remainder. Setting $y=0$ instead gives the least capacity that attains the error floor:

$$
C_{\min}=1.005+0.0125\min(z,1)+4.035\max(z-1,0),\qquad
C_{\rm floor}=1.005+4.0475z/2.
$$

Between these bounds, the accuracy and resource constraints bind. Substitution yields $x=(C-1.005-0.0125z)/4.0225$ and $y=z-2x$. Above the upper bound the call tie break selects $x=z/2,y=0$. Thus increasing capacity can change the optimal mixture without improving the lowest attainable error.

**Table 11. Capacity thresholds at all-true floor 87%.**

|Risk floor|Minimum feasible C|C for minimum error|
|---|---|---|
|0.54|1.005000000|1.005000000|
|0.94|1.009166667|1.679583333|
|0.95|1.017500000|3.028750000|
|0.96|3.707500000|4.377916667|

Appendix A lists every service-level agreement (SLA). Of 64 specifications, 15 are infeasible, 16 select a pure strategy and 33 select a mixture. These are counts of specifications, not deployment probabilities. Repeating a binding cap does not create new evidence.

### 5.7 Stressing the fitted allocation

For each coefficient we move a fraction $\Gamma$ from its point estimate toward the adverse endpoint of a marginal 95% Wilson interval, then reoptimize. Accuracy moves down and error moves up. The denominators are 100 controls, 200 risk choices and 50 risk choices per domain. Calls are held fixed.

**Table 12. Worst-domain error after reoptimization.** The final columns index $\Gamma$. A dash means continuous infeasibility.

|Plan|B|L|a|r|0|0.25|0.50|0.75|1|
|---|---|---|---|---|---|---|---|---|---|
|A|4|3|0.87|0.54|8.00%|10.71%|13.42%|16.13%|18.84%|
|B|2|2|0.95|0.95|9.02%|—|—|—|—|
|C|4|3|0.87|0.9|8.00%|10.71%|13.42%|16.13%|18.84%|
|D|4|3|0.87|0.95|8.03%|—|—|—|—|

In plan B the nominal mixture reaches 9.02% worst-domain error, below pure L2 at the same risk floor. Yet the first positive stress step already rules out the plan. This brackets the loss of feasibility without locating its exact threshold. Marginal intervals ignore dependence between conditions and do not provide joint coverage. Stress is not a probability of deployment failure.

## 6. Conclusion and limitations

A favorable tier is useful when it helps distinguish the applicable claim. It can reverse a correct choice when it favors the competing claim instead. The asymmetry matters: a modest gain on ordinary decoys can be exhausted by a much smaller share of misleading high-tier pages. The audit cannot tell us whether real traffic crosses that threshold. It measures disagreement between rating rules, not the frequency of false claims in a model's context.

The controlled results support checking scope, units and exceptions before allowing a tier to overturn a content comparison. They do not establish that any particular review strategy improves generated answers. The all-true control cannot reveal false blocking, and a forced choice cannot measure abstention. Development editing, shared bodies, one model run and post hoc coding limit generalization. The allocation was fitted and evaluated on the same questions. Expected calls omit queueing and do not guarantee response times.

The practical question is consequently narrower than whether to trust a source. It is whether a proposed check resolves the conflict that matters, at a cost the service can sustain, in the domain where its remaining errors are greatest.

### Outstanding evidence and publication items

- [PENDING_FULL_100Q_LIVE] Complete platform sampling and report coverage, overall and conditional mismatch, question-weighted U bounds and paired question-cluster bootstrap intervals.
- [PENDING_ADJUDICATION] Finish independent page and claim coding, report pre-arbitration agreement, and resolve boundary cases including W077.
- [PENDING_FACTORIAL] Counterbalance positions and separate label visibility, label accuracy and preference wording.
- [PENDING_SECOND_BASE_MODEL] Verify backend provenance and replicate under a frozen protocol. Other run directories alone are not replication evidence.
- [PENDING_POLICY_VALIDATION] Independently evaluate a frozen allocation, claim adoption, false blocking, latency, billed costs and any conditional trigger policy.
- [PENDING_REFERENCES] Verify primary citations, dataset versions and licenses against the study inventory before submission. Named resources in Section 2 are not a finalized bibliography.

## Appendix A. Complete nominal SLA frontier

Each row fixes the call cap, round cap and risk floor with $a=0.87$. Weights are ordered L0, L2, L4; L1 and L3 receive zero. Calls also equal rounds. Error is a fraction. Costs are CNY per thousand scenarios. The first cost is the least feasible expenditure; the last buys the displayed minimum error. For this grid the projected efficient set is a point or the segment between these endpoints. Interpolate only within a row. Dashes denote infeasibility. Rounding can affect weight sums.

|B|L|r|w0|w2|w4|Calls|Error|Min cost|Error at min cost|Cost at optimum|
|---|---|---|---|---|---|---|---|---|---|---|
|1.5|1.5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|1.5|1.5|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|1.5|1.5|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|1.5|1.5|0.96|—|—|—|—|—|—|—|—|
|1.5|2|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|1.5|2|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|1.5|2|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|1.5|2|0.96|—|—|—|—|—|—|—|—|
|1.5|3|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|1.5|3|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|1.5|3|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|1.5|3|0.96|—|—|—|—|—|—|—|—|
|1.5|5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|1.5|5|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|1.5|5|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|1.5|5|0.96|—|—|—|—|—|—|—|—|
|2|1.5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|2|1.5|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|2|1.5|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|2|1.5|0.96|—|—|—|—|—|—|—|—|
|2|2|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|2|2|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|2|2|0.95|0.244251|0.511498|0.244251|2.000000|0.090230|1.097135|0.100000|2.687210|
|2|2|0.96|—|—|—|—|—|—|—|—|
|2|3|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|2|3|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|2|3|0.95|0.244251|0.511498|0.244251|2.000000|0.090230|1.097135|0.100000|2.687210|
|2|3|0.96|—|—|—|—|—|—|—|—|
|2|5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|2|5|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|2|5|0.95|0.244251|0.511498|0.244251|2.000000|0.090230|1.097135|0.100000|2.687210|
|2|5|0.96|—|—|—|—|—|—|—|—|
|3|1.5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|3|1.5|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|3|1.5|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|3|1.5|0.96|—|—|—|—|—|—|—|—|
|3|2|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|3|2|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|3|2|0.95|0.244251|0.511498|0.244251|2.000000|0.090230|1.097135|0.100000|2.687210|
|3|2|0.96|—|—|—|—|—|—|—|—|
|3|3|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|3|3|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|3|3|0.95|0.492853|0.014295|0.492853|3.000000|0.080286|1.097135|0.100000|4.305606|
|3|3|0.96|—|—|—|—|—|—|—|—|
|3|5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|3|5|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|3|5|0.95|0.492853|0.014295|0.492853|3.000000|0.080286|1.097135|0.100000|4.305606|
|3|5|0.96|—|—|—|—|—|—|—|—|
|4|1.5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|4|1.5|0.94|0.788689|0.089289|0.122022|1.500000|0.081786|0.779002|0.086667|1.573365|
|4|1.5|0.95|0.119950|0.760099|0.119950|1.500000|0.095202|1.097135|0.100000|1.878011|
|4|1.5|0.96|—|—|—|—|—|—|—|—|
|4|2|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|4|2|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|4|2|0.95|0.244251|0.511498|0.244251|2.000000|0.090230|1.097135|0.100000|2.687210|
|4|2|0.96|—|—|—|—|—|—|—|—|
|4|3|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|4|3|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|4|3|0.95|0.492853|0.014295|0.492853|3.000000|0.080286|1.097135|0.100000|4.305606|
|4|3|0.96|—|—|—|—|—|—|—|—|
|4|5|0.54|1.000000|0.000000|0.000000|1.005000|0.080000|0.619935|0.080000|0.619935|
|4|5|0.94|0.833333|0.000000|0.166667|1.679583|0.080000|0.779002|0.086667|1.864002|
|4|5|0.95|0.500000|0.000000|0.500000|3.028750|0.080000|1.097135|0.100000|4.352135|
|4|5|0.96|0.072716|0.187901|0.739383|4.000000|0.083758|5.755268|0.086667|6.228649|

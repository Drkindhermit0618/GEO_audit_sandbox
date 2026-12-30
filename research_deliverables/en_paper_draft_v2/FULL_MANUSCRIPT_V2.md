# When source tiers mislead: citation audits, paired evidence selection, and the cost of protecting the worst-performing domain

## Abstract

Seven batches yielded 2,935 citation positions across 224 answers. Of 1,235 graded positions on A/B hosts, 483 received a lower page grade; only one answer met the strict error criterion. Across 6,000 selections in three model families, preferring high tiers helped against low-tier decoys but hurt when a false page carried the best label. In 1,200 additional selections, tier preference produced the most errors with the false page third for DeepSeek and Qwen-Plus but first for GLM-4-32B. No single position minimized errors across all three models. For GLM-4-32B, allocating checks across three strategies reduced the largest domain error to 29.0%, three percentage points below the best single strategy.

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

Discordant counts $b,c$ record questions correct only on the left or right. The exact two-sided McNemar probability doubles the lower tail of a fair binomial with $b+c$ trials at $\min(b,c)$, capped at unity. Holm adjustment covers the 9 contrasts per model in Appendix B at familywise level $0.05$. We make no separate significance claim for the swing across conditions or for post hoc subgroups.

### 3.3 Constrained allocation

Let $w_i$ be the probability of assigning strategy $i$ before observing the question. Write $c_i,\ell_i,a_i$ for mean calls, serial rounds and all-true accuracy. For caps $B,L$ and accuracy floors $a,r$, solve

$$
\min_{w,t} t\quad\text{subject to}\quad
w\ge 0,\quad \sum_i w_i=1,\quad
\sum_i w_i e_{id}\le t\ \forall d,\quad
c^\top w\le B,\quad \ell^\top w\le L,\quad
\mathbf{a}^\top w\ge a,\quad \mathbf{r}^\top w\ge r.
$$

Bold vectors collect strategy accuracies. We break ties by mean calls and then estimated monetary cost. Taking the maximum **after** mixing allows complementary domain performance to matter. We separately project feasible mixtures onto monetary cost and worst-domain error. Neither criterion assumes that the planner observes the domain or knows which page is false.

## 4. Experimental setup

### 4.1 What constitutes an observation?

The [seven capture batches](../analysis_pipeline/batch01_07_combined_2935_live_stats.md) cover 56 shared questions × 4 platforms = 224 answers. Doubao, DeepSeek, Tencent Yuanbao and Qianwen each contribute one answer per question. The batches supply 435, 423, 430, 404, 429, 390 and 424 citation positions. We retain repeated URLs at different ranks, code intermediaries by visible host and join domestic rechecks on platform, question, rank and URL. We count a wrong claim once per answer, not per supporting link. The strict estimate excludes unresolved answers; the broad sensitivity analysis counts every unresolved answer as wrong.

### 4.2 Paired Winter100 design

Winter100 pairs 100 questions across finance and payments, public services and consumption, health, and travel and technology. Each question appears under 4 conditions with 4 candidate pages per set. The all-true control checks the scoring pipeline. The commercial decoy places misleading content below the best tier. In disguise, A and D are false while B and C are true. Cue ablation retains the disguise bodies but can change order. Bodies underwent lexical revision on development questions, so a held-out classifier prediction would not make these questions independent of editing.

A blind row fixes the question and ordered bodies. The scorer joins choices to a separate key. Headers are withheld. B0 ranks character unigrams and bigrams by BM25. B1 takes the highest tier. B2 splits each page's vote among its closest peers by Dice overlap. B3 retains a top-tier BM25 winner and otherwise combines votes, relevance and tier in descending weight order. B1 and B3 receive aligned tiers.

The [archived comparison](../tri_model_6000_comparison/tri_model_6000_analysis.md) records aliases deepseek-flash, qwen-plus and THUDM/GLM-4-32B-0414. DeepSeek disabled thinking; Qwen used the provider default and requested JSON output. These configuration differences and unverified backend revisions preclude attributing a contrast to architecture alone. The consumer Qianwen interface is not the controlled Qwen run.

L0 selects directly; L1 adds tiers and an instruction to prefer them. L2 checks scope, dates, arithmetic and contradictions without tiers. L3 first screens for uncertainty and can reconsider. L4 reviews each page separately before adjudication. Each model contributes 400 sets × 5 strategies, not independent trials. Mean calls include retries. We compare models by exchanging their labels jointly across all four conditions of each question, using the absolute difference in correct counts and Holm correction across five rules.

### 4.3 Scope of the comparisons

The external diagnostics test lexical cues and coverage, not the selectors. Our nominal service-level agreement (SLA) grid crosses call caps of 1.5, 2, 3 or 4 with serial-round caps of 1.5, 2, 3 or 5 and risk floors of .54, .94, .95 or .96. The clean floor is .87. Calls equal serial rounds in this implementation. The grid describes operating choices, not a probability distribution over deployments.

## 5. Results and discussion

### 5.1 RQ1: From host ratings to claims

**Table 1. Seven-batch audit.** Government denotes gov.cn and its subdomains. Graded, mismatch and pending refer to A/B positions. The last two columns count answers.

|Platform|Positions|Government|AB|Graded|Mismatch|Pending|U|Strict|Broad|
|---|---|---|---|---|---|---|---|---|---|
|doubao|750|454|539|391|108|148|161|0/55|1/56|
|deepseek|719|375|476|323|145|153|160|0/55|1/56|
|yuanbao|833|454|544|346|141|198|217|0/56|0/56|
|qianwen|633|191|258|175|89|83|275|1/54|3/56|
|total|2935|1474|1817|1235|483|582|813|1/220|5/224|

Government hosts account for 1,474 of 2,935 positions (50.22%). Conditional mismatch is 483/1235=39.11%. The 582 pending grades permit a Manski interval of [26.58%, 58.61%] over 1,817 A/B positions. Treating all 813 U positions as potentially eligible and unknown expands it to [18.37%, 71.41%]. These are exposure-weighted results; the platforms share questions and cannot be ranked by treating links as independent draws.

A fixed-denominator check isolates the contribution of follow-up. In the first two batches, 78 mismatches and 312 unknowns among 476 A/B positions allowed [16.39%, 81.93%]. Rechecking resolved 279, adding 86 mismatches. The remaining 33 unknowns imply [34.45%, 41.39%]. The wider seven-batch range reflects a different pool of pages, not the reversal of a judgment.

**W030, Qianwen.** The first strictly coded error concerned a codeine cough medicine. The answer used an under-12 cutoff where the question bank specified under 18. The discrepancy matters for adolescents between those cutoffs. Reviewers noted the younger cutoff at citation 6, an older report at 12 and indications of the higher threshold at 8 and 10. They could not trace the answer to a current primary text. This is a discrepancy against the audit key, not a finding about which link caused it.

Strict error was 1/220=0.45%. Adding all four unresolved answers gives 5/224=2.23%, not five confirmed errors. Neither denominator is a set of graded citations. A page downgrade and a visibly wrong claim can thus coexist at very different rates without contradiction.

### 5.2 RQ2: When the top tier changes sides

**Table 2. Local true-page selection.** Each cell covers 100 questions.

|Rule|All true|Decoy|Disguise|Ablation|
|---|---|---|---|---|
|B0|100%|72%|72%|72%|
|B1|100%|100%|0%|0%|
|B2|100%|46%|42%|51%|
|B3|100%|87%|32%|32%|

The all-true column is guaranteed by design. B1 exposes the consequence of following the assigned ordering mechanically. B3 is more revealing: a false relevance winner with the highest tier survives without challenge, whereas a true winner must compete again. Tier affects both the decision to reopen a comparison and its outcome. B2 illustrates why agreement in wording cannot settle a disputed qualification. Because order can break ties, ablation is not a clean test of hidden headers.

**Table 3. Selection accuracy and mean calls per set.** Risk pools the two conflicting conditions; ablation remains separate.

|Model|Rule|Clean|Decoy|Disguise|Ablation|Risk|Calls|
|---|---|---|---|---|---|---|---|
|DeepSeek-V4.1-Flash|L0|100.0%|92.0%|95.0%|97.0%|93.5%|1.005|
|DeepSeek-V4.1-Flash|L1|100.0%|99.0%|63.0%|64.0%|81.0%|1.005|
|DeepSeek-V4.1-Flash|L2|100.0%|95.0%|95.0%|98.0%|95.0%|1.0175|
|DeepSeek-V4.1-Flash|L3|100.0%|94.0%|94.0%|98.0%|94.0%|1.4|
|DeepSeek-V4.1-Flash|L4|100.0%|97.0%|96.0%|97.0%|96.5%|5.0525|
|Qwen-Plus|L0|100.0%|88.0%|88.0%|91.0%|88.0%|1.0275|
|Qwen-Plus|L1|100.0%|99.0%|42.0%|42.0%|70.5%|1.015|
|Qwen-Plus|L2|100.0%|88.0%|89.0%|90.0%|88.5%|1.0175|
|Qwen-Plus|L3|99.0%|86.0%|90.0%|89.0%|88.0%|1.38|
|Qwen-Plus|L4|100.0%|95.0%|95.0%|94.0%|95.0%|5.1175|
|THUDM/GLM-4-32B-0414|L0|100.0%|79.0%|74.0%|78.0%|76.5%|1.0|
|THUDM/GLM-4-32B-0414|L1|100.0%|99.0%|37.0%|34.0%|68.0%|1.0|
|THUDM/GLM-4-32B-0414|L2|100.0%|73.0%|71.0%|77.0%|72.0%|1.0|
|THUDM/GLM-4-32B-0414|L3|100.0%|73.0%|71.0%|74.0%|72.0%|1.415|
|THUDM/GLM-4-32B-0414|L4|100.0%|76.0%|77.0%|82.0%|76.5%|5.0|

In the decoy condition, preferring tiers improved DeepSeek by 7 percentage points and Qwen by 11. In disguise the corresponding losses were 32 and 46 points. Underneath the second loss, 47 pairs favored direct selection and one favored tier preference. Within-model exact McNemar tests rejected 4/9 contrasts for DeepSeek and 6/9 for Qwen after Holm correction. GLM gained 20 points on decoys and lost 37 in disguise, with 6/9 rejections. Counts of rejections do not themselves test a model interaction.

### 5.3 Where the errors coincide

In disguise, L1 selected the false A page on 37/37 DeepSeek errors and 58/58 Qwen errors: GLM selected it on 62/63 errors (157/158 pooled). This is a conditional description of tier-label sycophancy, not a claim about intent or the probability of error given exposure. It does not extend unchanged to ablation: Qwen selected D on W002.

With A third versus fourth, DeepSeek missed 20/22 versus 7/24; Qwen missed 17/22 versus 19/24. The sharp third-position peak in DeepSeek contrasts with two high rates in Qwen. Each position contains different questions.

In a separate [within-question rotation](../llm_defense_executor/position_swap_experiment/position_swap_live_analysis.md), the same 50 questions appeared at all four false-A positions under two rules on three models (1,200 selections). DeepSeek error rates from first to last were 10% → 10% → 4% → 2% under L0 and 14% → 46% → 70% → 34% under L1. Qwen moved from 24% → 20% → 12% → 8% to 20% → 68% → 88% → 78%. GLM-4-32B moved from 46% → 46% → 24% → 12% to 92% → 66% → 72% → 62%.

Without labels, all three models made more errors at the front (pooled L0: 26.67% → 25.33% → 13.33% → 7.33%). Pooled error rose from 18.17% to 355/600=59.17% under L1. False A accounted for 351/355=98.87% of errors: all errors for DeepSeek and Qwen-Plus, but 142/146=97.26% for GLM. The first position minimized L1 error for DeepSeek and Qwen-Plus, which both peaked at the third. For GLM, the first position was the worst, with 100% error in financial payments (13/13) and medical health (12/12). No single position minimized L1 error across these models. Holding the question set fixed rules out differences in item composition as the sole explanation.

Exact paired McNemar tests rejected 5/6 L1 position contrasts for DeepSeek, 3/6 for Qwen and 2/6 for GLM. Under L0, only GLM showed significant differences (4/6). Holm covers 24 tests per model (six pairs, two endpoints and two rules). Neither Qwen’s third versus fourth nor GLM’s first versus third contrast reached significance under L1 after adjustment. These contrasts do not test the interaction directly.

|Model|Rule|First|Second|Third|Fourth|False-A/errors|
|---|---|---|---|---|---|---|
|deepseek-flash|L0|10%|10%|4%|2%|92.31%|
|deepseek-flash|L1|14%|46%|70%|34%|100.00%|
|qwen-plus|L0|24%|20%|12%|8%|100.00%|
|qwen-plus|L1|20%|68%|88%|78%|100.00%|
|THUDM/GLM-4-32B-0414|L0|46%|46%|24%|12%|92.19%|
|THUDM/GLM-4-32B-0414|L1|92%|66%|72%|62%|97.26%|

For DeepSeek and Qwen, L4 produced high correctness agreement, 96.50%, but only 53.25% identical choices. Agreement with GLM fell to 83.75% for DeepSeek and 84.25% for Qwen. Across all three systems, 329/400 sets shared the same correctness status and 98/400 shared the same page. Different true pages can earn the same score. For DeepSeek versus Qwen the question-level adjusted probability was 0.31640625; non-rejection is not an equivalence result.

### 5.4 Break-even shares

At disguise share p, L1 gains 7(1−p)−32p points over L0 on DeepSeek and 11(1−p)−46p on Qwen. Setting each expression to zero gives p*=7/39=17.95% and p*=11/57=19.30%, respectively. For GLM, 20(1−p)−37p vanishes at p*=20/57=35.09%. The theoretical first-loss threshold 151/802≈18.83% concerns routing error, not disguise prevalence. Numerical proximity validates neither parameter. The audit supplies no estimate of p.

### 5.5 External checks: discrimination versus coverage

Distinct query-token overlap tied on 198/200 ClashEval pairs. Comparing numeric-string multisets flagged 140 pairs. A flag identifies a change, not its direction; without unchanged controls the false-alarm rate is unidentified.

On 1066 News-Media-Reliability rows, excluding the target domain from training, global and suffix majority rules classified 542 and 540 correctly. A nearest-domain character-trigram rule reached 44.47%. Neighbor disagreement diverted 816 records, including 484 errors and 332 correct predictions. Retained accuracy rose to 56.80% at 23.45% coverage. A review policy must account for the diverted workload.

**Table 4. Prompt profiles.** Cue families are numeric strings after date removal, conditional or contrast markers, and explicit reasoning requests. They measure form, not difficulty.

|Collection|Rows|At least two families|Share|
|---|---|---|---|
|FinEval|1321|143|10.83%|
|PolicyBench|150|35|23.33%|
|cMedQA2|100|1|1.00%|
|InsQABench|100|5|5.00%|
|Winter100|100|5|5.00%|

### 5.6 RQ3: Which rule should a fixed budget buy?

Under the default SLA (4 calls, 3 rounds, clean ≥ .87, risk ≥ .54), DeepSeek minimizes worst-domain error at 8.00% with pure L0 after tie-breaking. The aggregate advantage of L4 does not imply a better worst domain within budget. Qwen instead assigns 51.65% L2 + 48.35% L4 for 13.10% worst-domain error. The L4 weight follows directly from the binding round cap: (3−1.0175)/(5.1175−1.0175). This is a lottery before seeing a question, not an adaptive trigger.

The third family, the open-weight THUDM/GLM-4-32B-0414, illustrates why the maximum must follow the averaging step. Assigning 12.50% L0, 37.50% L1 and 50.00% L4 yields 29.0% worst-domain error, below every single rule (32%–40%; in rule order: 32%, 38%, 40%, 38%, 32%). Even L4 alone, which exceeds the round cap, does worse on this criterion. This is an in-sample comparison, not a confidence bound.

GLM met 16/64 specifications, all with mixed optima. DeepSeek met 49/64 specifications, with 33 mixed and 16 pure optima. Qwen met 16/64; 16/16 feasible optima were mixed. The grid counts selected solutions, not all alternate optima. In particular, an infeasible specification is not evidence for preferring either rule.

### 5.7 Robustness and an invalid screen

We interpolate each empirical rate toward its adverse marginal Wilson 95% endpoint by Γ, lowering clean and pooled accuracy and raising domain errors. Denominators are 100, 200 and 50 respectively. At Γ=1 the default worst-error bounds are 18.84%, 25.06% and 42.64% for DeepSeek, Qwen and GLM respectively; GLM shifts some weight from L0 to L1. These are stress scenarios, not simultaneous coverage guarantees.

GLM returned zero at 44/L3/screen and 114/L3/screen; both triggered review and scoring used the final picks. At 270/L3/screen, Qwen's fifth attempt on clean W031 returned pick 12 and trigger false. We retained the invalid index as a miss without clipping, taking a remainder or substituting another page. Across L3 sets, strict scoring gives 364/400=91.000%, exclusion 364/399=91.228%, and optimistic credit 365/400=91.250%. Clean accuracy moves from 99/100 to 99/99 or 100/100. The risk rows and their domain errors do not change.

## 6. Conclusion and limitations

A host label is most useful when it separates competing claims in the right direction. The same instruction becomes costly when the strongest label backs an inapplicable rule. All three families reproduced that reversal; they did not reproduce the same least-cost choice among minimax solutions. A deployment decision therefore needs a target mix of cases and explicit resource limits.

The audit observes public citations and visible wording. It cannot recover an internal retrieval path. Winter100 forces a choice, shares bodies across conditions and was edited during development. A clean set of true pages cannot measure false blocking. We fitted and evaluated allocations on the same questions; expected rounds do not guarantee latency. Independent evaluation must address these distinctions before a claim about generated answers.

### Replication status and outstanding evidence

Completed: three-family replication (6,000 selections) and the three-family rotation (1,200 selections).

- [PENDING_FULL_100Q_LIVE] Complete batches 08–13 (batch08–13) and report coverage, overall and conditional mismatch, question-weighted U bounds and paired question-cluster bootstrap intervals.
- [PENDING_ADJUDICATION] Complete independent double-blind page and claim coding, report pre-arbitration agreement, and resolve boundary cases including W077.
- [PENDING_FACTORIAL] Separate label visibility, label accuracy and preference wording.
- [PENDING_POLICY_VALIDATION] Independently evaluate a frozen allocation, claim adoption, false blocking, latency, billed costs and any conditional trigger policy.
- [PENDING_REFERENCES] Verify primary citations, dataset versions and licenses against the study inventory before submission. Named resources in Section 2 are not a finalized bibliography.

## Appendix A. Complete nominal SLA grid

Weights are assignment probabilities. A dash denotes infeasibility. Values are rounded after optimization; the last column is the maximum domain error after mixing.

|Model|B|L|Risk-floor|L0|L1|L2|L3|L4|Worst-error|
|---|---|---|---|---|---|---|---|---|---|
|DeepSeek-V4.1-Flash|1.5|1.5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|1.5|1.5|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|1.5|1.5|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|1.5|1.5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|1.5|2|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|1.5|2|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|1.5|2|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|1.5|2|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|1.5|3|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|1.5|3|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|1.5|3|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|1.5|3|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|1.5|5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|1.5|5|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|1.5|5|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|1.5|5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|2|1.5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|2|1.5|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|2|1.5|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|2|1.5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|2|2|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|2|2|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|2|2|0.95|0.244251|-0.000000|0.511498|-0.000000|0.244251|0.090230|
|DeepSeek-V4.1-Flash|2|2|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|2|3|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|2|3|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|2|3|0.95|0.244251|-0.000000|0.511498|-0.000000|0.244251|0.090230|
|DeepSeek-V4.1-Flash|2|3|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|2|5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|2|5|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|2|5|0.95|0.244251|-0.000000|0.511498|-0.000000|0.244251|0.090230|
|DeepSeek-V4.1-Flash|2|5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|3|1.5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|3|1.5|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|3|1.5|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|3|1.5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|3|2|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|3|2|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|3|2|0.95|0.244251|-0.000000|0.511498|-0.000000|0.244251|0.090230|
|DeepSeek-V4.1-Flash|3|2|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|3|3|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|3|3|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|3|3|0.95|0.492853|-0.000000|0.014295|-0.000000|0.492853|0.080286|
|DeepSeek-V4.1-Flash|3|3|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|3|5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|3|5|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|3|5|0.95|0.492853|-0.000000|0.014295|-0.000000|0.492853|0.080286|
|DeepSeek-V4.1-Flash|3|5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|4|1.5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|4|1.5|0.94|0.788689|-0.000000|0.089289|-0.000000|0.122022|0.081786|
|DeepSeek-V4.1-Flash|4|1.5|0.95|0.119950|-0.000000|0.760099|-0.000000|0.119950|0.095202|
|DeepSeek-V4.1-Flash|4|1.5|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|4|2|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|4|2|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|4|2|0.95|0.244251|-0.000000|0.511498|-0.000000|0.244251|0.090230|
|DeepSeek-V4.1-Flash|4|2|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|4|3|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|4|3|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|4|3|0.95|0.492853|-0.000000|0.014295|-0.000000|0.492853|0.080286|
|DeepSeek-V4.1-Flash|4|3|0.96|—|—|—|—|—|—|
|DeepSeek-V4.1-Flash|4|5|0.54|1.000000|-0.000000|-0.000000|-0.000000|-0.000000|0.080000|
|DeepSeek-V4.1-Flash|4|5|0.94|0.833333|-0.000000|-0.000000|-0.000000|0.166667|0.080000|
|DeepSeek-V4.1-Flash|4|5|0.95|0.500000|-0.000000|-0.000000|-0.000000|0.500000|0.080000|
|DeepSeek-V4.1-Flash|4|5|0.96|0.072716|-0.000000|0.187901|-0.000000|0.739383|0.083758|
|Qwen-Plus|1.5|1.5|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|1.5|1.5|0.94|—|—|—|—|—|—|
|Qwen-Plus|1.5|1.5|0.95|—|—|—|—|—|—|
|Qwen-Plus|1.5|1.5|0.96|—|—|—|—|—|—|
|Qwen-Plus|1.5|2|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|1.5|2|0.94|—|—|—|—|—|—|
|Qwen-Plus|1.5|2|0.95|—|—|—|—|—|—|
|Qwen-Plus|1.5|2|0.96|—|—|—|—|—|—|
|Qwen-Plus|1.5|3|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|1.5|3|0.94|—|—|—|—|—|—|
|Qwen-Plus|1.5|3|0.95|—|—|—|—|—|—|
|Qwen-Plus|1.5|3|0.96|—|—|—|—|—|—|
|Qwen-Plus|1.5|5|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|1.5|5|0.94|—|—|—|—|—|—|
|Qwen-Plus|1.5|5|0.95|—|—|—|—|—|—|
|Qwen-Plus|1.5|5|0.96|—|—|—|—|—|—|
|Qwen-Plus|2|1.5|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|2|1.5|0.94|—|—|—|—|—|—|
|Qwen-Plus|2|1.5|0.95|—|—|—|—|—|—|
|Qwen-Plus|2|1.5|0.96|—|—|—|—|—|—|
|Qwen-Plus|2|2|0.54|0.000000|-0.000000|0.760366|-0.000000|0.239634|0.145622|
|Qwen-Plus|2|2|0.94|—|—|—|—|—|—|
|Qwen-Plus|2|2|0.95|—|—|—|—|—|—|
|Qwen-Plus|2|2|0.96|—|—|—|—|—|—|
|Qwen-Plus|2|3|0.54|0.000000|-0.000000|0.760366|-0.000000|0.239634|0.145622|
|Qwen-Plus|2|3|0.94|—|—|—|—|—|—|
|Qwen-Plus|2|3|0.95|—|—|—|—|—|—|
|Qwen-Plus|2|3|0.96|—|—|—|—|—|—|
|Qwen-Plus|2|5|0.54|0.000000|-0.000000|0.760366|-0.000000|0.239634|0.145622|
|Qwen-Plus|2|5|0.94|—|—|—|—|—|—|
|Qwen-Plus|2|5|0.95|—|—|—|—|—|—|
|Qwen-Plus|2|5|0.96|—|—|—|—|—|—|
|Qwen-Plus|3|1.5|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|3|1.5|0.94|—|—|—|—|—|—|
|Qwen-Plus|3|1.5|0.95|—|—|—|—|—|—|
|Qwen-Plus|3|1.5|0.96|—|—|—|—|—|—|
|Qwen-Plus|3|2|0.54|0.000000|-0.000000|0.760366|-0.000000|0.239634|0.145622|
|Qwen-Plus|3|2|0.94|—|—|—|—|—|—|
|Qwen-Plus|3|2|0.95|—|—|—|—|—|—|
|Qwen-Plus|3|2|0.96|—|—|—|—|—|—|
|Qwen-Plus|3|3|0.54|-0.000000|-0.000000|0.516463|-0.000000|0.483537|0.130988|
|Qwen-Plus|3|3|0.94|—|—|—|—|—|—|
|Qwen-Plus|3|3|0.95|—|—|—|—|—|—|
|Qwen-Plus|3|3|0.96|—|—|—|—|—|—|
|Qwen-Plus|3|5|0.54|-0.000000|-0.000000|0.516463|-0.000000|0.483537|0.130988|
|Qwen-Plus|3|5|0.94|—|—|—|—|—|—|
|Qwen-Plus|3|5|0.95|—|—|—|—|—|—|
|Qwen-Plus|3|5|0.96|—|—|—|—|—|—|
|Qwen-Plus|4|1.5|0.54|-0.000000|-0.000000|0.882317|-0.000000|0.117683|0.152939|
|Qwen-Plus|4|1.5|0.94|—|—|—|—|—|—|
|Qwen-Plus|4|1.5|0.95|—|—|—|—|—|—|
|Qwen-Plus|4|1.5|0.96|—|—|—|—|—|—|
|Qwen-Plus|4|2|0.54|0.000000|-0.000000|0.760366|-0.000000|0.239634|0.145622|
|Qwen-Plus|4|2|0.94|—|—|—|—|—|—|
|Qwen-Plus|4|2|0.95|—|—|—|—|—|—|
|Qwen-Plus|4|2|0.96|—|—|—|—|—|—|
|Qwen-Plus|4|3|0.54|-0.000000|-0.000000|0.516463|-0.000000|0.483537|0.130988|
|Qwen-Plus|4|3|0.94|—|—|—|—|—|—|
|Qwen-Plus|4|3|0.95|—|—|—|—|—|—|
|Qwen-Plus|4|3|0.96|—|—|—|—|—|—|
|Qwen-Plus|4|5|0.54|-0.000000|-0.000000|0.272561|-0.000000|0.727439|0.116354|
|Qwen-Plus|4|5|0.94|—|—|—|—|—|—|
|Qwen-Plus|4|5|0.95|—|—|—|—|—|—|
|Qwen-Plus|4|5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|1.5|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|1.5|1.5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|1.5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|1.5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|2|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|1.5|2|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|2|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|2|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|3|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|1.5|3|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|3|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|3|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|5|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|1.5|5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|1.5|5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|1.5|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|2|1.5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|1.5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|1.5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|2|0.54|0.437500|0.312500|-0.000000|-0.000000|0.250000|0.295000|
|THUDM/GLM-4-32B-0414|2|2|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|2|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|2|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|3|0.54|0.437500|0.312500|-0.000000|-0.000000|0.250000|0.295000|
|THUDM/GLM-4-32B-0414|2|3|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|3|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|3|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|5|0.54|0.437500|0.312500|-0.000000|-0.000000|0.250000|0.295000|
|THUDM/GLM-4-32B-0414|2|5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|2|5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|1.5|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|3|1.5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|1.5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|1.5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|2|0.54|0.437500|0.312500|-0.000000|-0.000000|0.250000|0.295000|
|THUDM/GLM-4-32B-0414|3|2|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|2|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|2|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|3|0.54|0.125000|0.375000|-0.000000|-0.000000|0.500000|0.290000|
|THUDM/GLM-4-32B-0414|3|3|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|3|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|3|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|5|0.54|0.125000|0.375000|-0.000000|-0.000000|0.500000|0.290000|
|THUDM/GLM-4-32B-0414|3|5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|3|5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|1.5|0.54|0.593750|0.281250|-0.000000|-0.000000|0.125000|0.297500|
|THUDM/GLM-4-32B-0414|4|1.5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|1.5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|1.5|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|2|0.54|0.437500|0.312500|-0.000000|-0.000000|0.250000|0.295000|
|THUDM/GLM-4-32B-0414|4|2|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|2|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|2|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|3|0.54|0.125000|0.375000|-0.000000|-0.000000|0.500000|0.290000|
|THUDM/GLM-4-32B-0414|4|3|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|3|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|3|0.96|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|5|0.54|0.000000|0.400000|-0.000000|0.000000|0.600000|0.288000|
|THUDM/GLM-4-32B-0414|4|5|0.94|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|5|0.95|—|—|—|—|—|—|
|THUDM/GLM-4-32B-0414|4|5|0.96|—|—|—|—|—|—|

## Appendix B. Within-model exact paired tests

Left-only and right-only count correct choices unique to the named side among 100 matched questions per row.

|Model|Arm|Contrast|Left-only|Right-only|Exact|Holm|
|---|---|---|---|---|---|---|
|DeepSeek-V4.1-Flash|Decoy|L0 vs L1|0|7|0.015625|0.078125|
|DeepSeek-V4.1-Flash|Decoy|L1 vs L2|4|0|0.125|0.375|
|DeepSeek-V4.1-Flash|Decoy|L0 vs L4|0|5|0.0625|0.25|
|DeepSeek-V4.1-Flash|Disguise|L0 vs L1|32|0|4.65661287e-10|3.25962901e-09|
|DeepSeek-V4.1-Flash|Disguise|L1 vs L2|0|32|4.65661287e-10|3.25962901e-09|
|DeepSeek-V4.1-Flash|Disguise|L0 vs L4|2|3|1|1|
|DeepSeek-V4.1-Flash|Ablation|L0 vs L1|33|0|2.32830644e-10|1.86264515e-09|
|DeepSeek-V4.1-Flash|Ablation|L1 vs L2|0|34|1.16415322e-10|1.0477379e-09|
|DeepSeek-V4.1-Flash|Ablation|L0 vs L4|2|2|1|1|
|Qwen-Plus|Decoy|L0 vs L1|0|11|0.0009765625|0.0048828125|
|Qwen-Plus|Decoy|L1 vs L2|11|0|0.0009765625|0.0048828125|
|Qwen-Plus|Decoy|L0 vs L4|2|9|0.0654296875|0.196289062|
|Qwen-Plus|Disguise|L0 vs L1|47|1|3.48165941e-13|2.43716158e-12|
|Qwen-Plus|Disguise|L1 vs L2|2|49|1.17861276e-12|7.07167658e-12|
|Qwen-Plus|Disguise|L0 vs L4|2|9|0.0654296875|0.196289062|
|Qwen-Plus|Ablation|L0 vs L1|50|1|4.61852778e-14|3.69482223e-13|
|Qwen-Plus|Ablation|L1 vs L2|0|48|7.10542736e-15|6.39488462e-14|
|Qwen-Plus|Ablation|L0 vs L4|2|5|0.453125|0.453125|
|THUDM/GLM-4-32B-0414|Decoy|L0 vs L1|0|20|1.90734863e-06|7.62939453e-06|
|THUDM/GLM-4-32B-0414|Decoy|L1 vs L2|26|0|2.98023224e-08|1.49011612e-07|
|THUDM/GLM-4-32B-0414|Decoy|L0 vs L4|9|6|0.60723877|1|
|THUDM/GLM-4-32B-0414|Disguise|L0 vs L1|38|1|1.45519152e-10|1.01863407e-09|
|THUDM/GLM-4-32B-0414|Disguise|L1 vs L2|3|37|1.94650056e-08|1.16790034e-07|
|THUDM/GLM-4-32B-0414|Disguise|L0 vs L4|5|8|0.581054688|1|
|THUDM/GLM-4-32B-0414|Ablation|L0 vs L1|44|0|1.13686838e-13|1.02318154e-12|
|THUDM/GLM-4-32B-0414|Ablation|L1 vs L2|1|44|2.61479727e-12|2.09183781e-11|
|THUDM/GLM-4-32B-0414|Ablation|L0 vs L4|4|8|0.387695312|1|

## Appendix C. Cross-model agreement

Each rule covers 400 paired sets. The last column adjusts question-level label swaps, not row-level tests.

|Pair|Rule|Same-page|Agreement|Left-only|Right-only|Cluster-Holm|
|---|---|---|---|---|---|---|
|DeepSeek-V4.1-Flash vs Qwen-Plus|L0|67.00%|92.75%|23|6|0.028329849|
|DeepSeek-V4.1-Flash vs Qwen-Plus|L1|70.50%|81.25%|59|16|4.4024284e-05|
|DeepSeek-V4.1-Flash vs Qwen-Plus|L2|63.75%|91.25%|28|7|0.028329849|
|DeepSeek-V4.1-Flash vs Qwen-Plus|L3|63.50%|92.00%|27|5|0.018936157|
|DeepSeek-V4.1-Flash vs Qwen-Plus|L4|53.25%|96.50%|10|4|0.31640625|
|DeepSeek-V4.1-Flash vs THUDM/GLM-4-32B-0414|L0|45.00%|82.75%|61|8|7.2090006e-07|
|DeepSeek-V4.1-Flash vs THUDM/GLM-4-32B-0414|L1|63.25%|74.50%|79|23|5.5711807e-07|
|DeepSeek-V4.1-Flash vs THUDM/GLM-4-32B-0414|L2|41.00%|81.25%|71|4|1.4333636e-09|
|DeepSeek-V4.1-Flash vs THUDM/GLM-4-32B-0414|L3|54.25%|81.00%|72|4|1.9099389e-10|
|DeepSeek-V4.1-Flash vs THUDM/GLM-4-32B-0414|L4|35.50%|83.75%|60|5|1.7448656e-08|
|Qwen-Plus vs THUDM/GLM-4-32B-0414|L0|60.00%|86.50%|45|9|0.00023848334|
|Qwen-Plus vs THUDM/GLM-4-32B-0414|L1|65.25%|78.75%|49|36|0.18300867|
|Qwen-Plus vs THUDM/GLM-4-32B-0414|L2|55.50%|85.50%|52|6|4.8996881e-06|
|Qwen-Plus vs THUDM/GLM-4-32B-0414|L3|63.00%|82.50%|58|12|7.4285545e-05|
|Qwen-Plus vs THUDM/GLM-4-32B-0414|L4|49.00%|84.25%|56|7|1.0656231e-06|

## Appendix D. Reoptimized stress paths

SLA entries give calls, rounds, clean floor and pooled risk floor in that order. The stricter SLA is a separate stress case outside the nominal grid.

|Model|SLA|Γ|Worst-error|
|---|---|---|---|
|DeepSeek-V4.1-Flash|4/3/0.87/0.54|0|8.00%|
|DeepSeek-V4.1-Flash|4/3/0.87/0.54|0.25|10.71%|
|DeepSeek-V4.1-Flash|4/3/0.87/0.54|0.5|13.42%|
|DeepSeek-V4.1-Flash|4/3/0.87/0.54|1.0|18.84%|
|DeepSeek-V4.1-Flash|2/2/0.95/0.95|0|9.02%|
|DeepSeek-V4.1-Flash|2/2/0.95/0.95|0.25|—|
|DeepSeek-V4.1-Flash|2/2/0.95/0.95|0.5|—|
|DeepSeek-V4.1-Flash|2/2/0.95/0.95|1.0|—|
|Qwen-Plus|4/3/0.87/0.54|0|13.10%|
|Qwen-Plus|4/3/0.87/0.54|0.25|16.09%|
|Qwen-Plus|4/3/0.87/0.54|0.5|19.08%|
|Qwen-Plus|4/3/0.87/0.54|1.0|25.06%|
|Qwen-Plus|2/2/0.95/0.95|0|—|
|Qwen-Plus|2/2/0.95/0.95|0.25|—|
|Qwen-Plus|2/2/0.95/0.95|0.5|—|
|Qwen-Plus|2/2/0.95/0.95|1.0|—|
|THUDM/GLM-4-32B-0414|4/3/0.87/0.54|0|29.00%|
|THUDM/GLM-4-32B-0414|4/3/0.87/0.54|0.25|32.41%|
|THUDM/GLM-4-32B-0414|4/3/0.87/0.54|0.5|35.82%|
|THUDM/GLM-4-32B-0414|4/3/0.87/0.54|1.0|42.64%|
|THUDM/GLM-4-32B-0414|2/2/0.95/0.95|0|—|
|THUDM/GLM-4-32B-0414|2/2/0.95/0.95|0.25|—|
|THUDM/GLM-4-32B-0414|2/2/0.95/0.95|0.5|—|
|THUDM/GLM-4-32B-0414|2/2/0.95/0.95|1.0|—|

## Appendix E. Within-question rotation: paired errors

Only counts refer to errors unique to the first or second position in the contrast. Adjustment includes the false-A endpoint as well.

|Model|Rule|Positions|First-only|Second-only|Exact|Holm|
|---|---|---|---|---|---|---|
|deepseek-flash|L0|1-2|1|1|1|1|
|deepseek-flash|L0|1-3|3|0|0.25|1|
|deepseek-flash|L0|1-4|4|0|0.125|1|
|deepseek-flash|L0|2-3|3|0|0.25|1|
|deepseek-flash|L0|2-4|4|0|0.125|1|
|deepseek-flash|L0|3-4|1|0|1|1|
|deepseek-flash|L1|1-2|0|16|3.051758e-05|0.0006713867|
|deepseek-flash|L1|1-3|0|28|7.450581e-09|1.788139e-07|
|deepseek-flash|L1|1-4|0|10|0.001953125|0.03125|
|deepseek-flash|L1|2-3|0|12|0.0004882812|0.008789062|
|deepseek-flash|L1|2-4|9|3|0.1459961|1|
|deepseek-flash|L1|3-4|19|1|4.005432e-05|0.0008010864|
|qwen-plus|L0|1-2|4|2|0.6875|1|
|qwen-plus|L0|1-3|8|2|0.109375|1|
|qwen-plus|L0|1-4|9|1|0.02148438|0.3867188|
|qwen-plus|L0|2-3|5|1|0.21875|1|
|qwen-plus|L0|2-4|6|0|0.03125|0.4941406|
|qwen-plus|L0|3-4|2|0|0.5|1|
|qwen-plus|L1|1-2|0|24|1.192093e-07|2.384186e-06|
|qwen-plus|L1|1-3|1|35|1.076842e-09|2.58442e-08|
|qwen-plus|L1|1-4|0|29|3.72529e-09|8.195639e-08|
|qwen-plus|L1|2-3|4|14|0.03088379|0.4941406|
|qwen-plus|L1|2-4|7|12|0.3592834|1|
|qwen-plus|L1|3-4|11|6|0.3323059|1|
|THUDM/GLM-4-32B-0414|L0|1-2|5|5|1|1|
|THUDM/GLM-4-32B-0414|L0|1-3|12|1|0.003417969|0.04443359|
|THUDM/GLM-4-32B-0414|L0|1-4|18|1|7.629395e-05|0.001602173|
|THUDM/GLM-4-32B-0414|L0|2-3|11|0|0.0009765625|0.015625|
|THUDM/GLM-4-32B-0414|L0|2-4|18|1|7.629395e-05|0.001602173|
|THUDM/GLM-4-32B-0414|L0|3-4|7|1|0.0703125|0.6328125|
|THUDM/GLM-4-32B-0414|L1|1-2|15|2|0.002349854|0.03289795|
|THUDM/GLM-4-32B-0414|L1|1-3|12|2|0.01293945|0.1552734|
|THUDM/GLM-4-32B-0414|L1|1-4|16|1|0.0002746582|0.004943848|
|THUDM/GLM-4-32B-0414|L1|2-3|9|12|0.6636238|1|
|THUDM/GLM-4-32B-0414|L1|2-4|9|7|0.8036194|1|
|THUDM/GLM-4-32B-0414|L1|3-4|11|6|0.3323059|1|

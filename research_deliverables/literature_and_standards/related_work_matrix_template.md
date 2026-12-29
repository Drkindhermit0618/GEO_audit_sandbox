# Related Work | Comparing source ratings, page evidence and verification cost

生成式引擎优化（Generative Engine Optimization，GEO）是本文讨论的起点。The comparison asks what changes when a search system checks the cited page rather than relying on the reputation of its host.

## Working matrix for the manuscript

Use one row per paper. The rows below are extraction questions, not findings about the literature. Replace each [VERIFY] only after checking the original paper. Keep the study setting, outcome denominator and evidence location together.

| Research stream | Study | Intervention or observation | Unit and comparator to extract | Outcome to check | Question for our study |
|---|---|---|---|---|---|
| GEO poisoning and manipulation | [VERIFY] | Does the study change wording, placement or factual content? Is intent known by design? | Same query before and after the change; identify what else varies | Visibility, citation share or endorsement of a false claim? | Can a source gain a citation without its claim appearing in the answer? |
| RAG and search robustness | [VERIFY] | Does the method filter retrieved pages, isolate evidence or check the answer? | Same query and retrieved set; identify the undefended comparator | Erroneous adoption on conflict cases, false blocking and accuracy on clean cases | Does protection persist when the official page itself is wrong? |
| Source credibility grading | [VERIFY] | Who assigns the rating, and does it describe a publisher, a page or a claim? | Pages nested within hosts; record how unrated hosts enter the denominator | Rating disagreement, factual accuracy or agreement with human labels? | How often does a page receive a lower rating conditional on an A/B host proxy? |
| Cost-aware defense and operations research | [VERIFY] | Is verification fixed, randomized or triggered by observable cues? | Policy per query under a shared budget; identify the feasible alternatives | Worst-group error, calls, serial rounds and quality constraints | When does selective checking improve on a fixed policy at the same budget? |

**Extraction record.** Citation key: [VERIFY] · title and version: [VERIFY] · DOI or publisher link: [VERIFY] · section/table and supporting passage: [VERIFY] · corpus, split and access terms: [VERIFY] · comparison and denominator: [VERIFY] · result with uncertainty: [VERIFY] · reviewer and date: [VERIFY]. If a field is absent after full-text review, record “not reported” and the section checked. Never enter zero for missing evidence.

## Public data: what each comparison can establish

The [repository audit](../data_sourcing/public_datasets_audit.md) covers descriptions and examples. These are candidate checks, not reported experiments or substitutes for platform observations.

| Candidate | Reusable evidence | Limit on interpretation |
|---|---|---|
| ClashEval / ConflictQA | Pair original and altered passages, or compare conflicting explanations against a reference answer. | Conflict alone identifies neither deliberate poisoning nor a commercial relationship. |
| RAGBench (covidqa) | Trace a response sentence to a supporting passage. | A passage can support a false statement. Check truth separately. |
| News-Media-Reliability / CHEF | Test host matching with the former and claim–evidence judgments with the latter. | Neither provides a ready-made Chinese host–page rating pair. Do not transfer labels to unknown hosts. |
| FinEval (development split) | Construct a clean financial question check after reviewing permissions. | Exam accuracy does not measure search behavior, verification calls or latency. Collect costs separately. |

## Positioning paragraphs

**Visibility and adoption.** Work on search manipulation [VERIFY] motivates a distinction between being cited and being believed. We record whether a source is visible and whether the answer endorses a specific claim. A commercial disclosure describes a publishing relationship. It does not establish falsity or intent. Only the local experiment assigns a manipulation condition.

**Robust retrieval.** To compare retrieval and generation defenses [VERIFY], we hold BM25 retrieval depth, retrieved candidates and generation settings fixed within each query. We compare the undefended system with host-level and page-level rules, isolated aggregation and automated page assessment. A commercial page on a reputable host (H) and an erroneous official page (L) test different reasons why a host rating may fail. We report clean-answer accuracy and false blocking alongside error adoption.

**The unit of credibility.** Research on source ratings and claim verification [VERIFY] raises a measurement question: what does a host rating tell us about an individual page? We estimate downward disagreement among citations with A/B host proxies and report best- and worst-case bounds for unrated hosts (U). We resample queries for platform and defense comparisons. We evaluate the page classifier on pages. A downgrade alone says nothing about whether the answer is wrong.

**Verification as a decision.** Budgeted verification [VERIFY] asks which queries warrant another check. In the main comparison, we trace the trade-off between erroneous adoption and incremental cost under limits on false blocking, clean-accuracy loss and verification expenditure. In a separate [operations research scenario](../or_defense_v2_three_constraints/or_model_for_advisor.md), we minimize the larger of the H and L error rates subject to call and serial-round budgets and accuracy floors. Serial rounds measure sequential work, not elapsed time. We select policies on development data and reserve independent evaluation for a single later check.

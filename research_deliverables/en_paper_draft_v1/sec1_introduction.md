# 1. Introduction

Generative Engine Optimization (GEO) raises a question about the limits of source grading: when does knowing who hosts a page help a search system decide which claim to trust? Consider a question about eligibility for a benefit. A commercial guide on a public institution's website may omit a qualifying condition. The institution's own notice may also state an incorrect deadline. Checking the publisher can distinguish the guide from the notice. It cannot settle the deadline.

The distinction matters at three points in a search system. An auditor can compare a host grade with an independent assessment of the cited page. A selector must choose among competing pages. A generator can endorse, qualify, or reject a claim on the selected page. Counting citations collapses these decisions: a rebuttal and an endorsement can cite the same source. We therefore ask three questions.

- **RQ1 — Measurement.** Across Doubao, DeepSeek, Tencent Yuanbao, and Qianwen, how often does an A/B domain proxy exceed the page rating, both among all assessable citations with resolved proxies and within the A/B subset? How sensitive are these estimates to unresolved hosts, and when does an answer visibly endorse a documented error?
- **RQ2 — Selection.** How does the advantage of grade-aware selection over text relevance change when the false page moves from a low-rated commercial source to a highly rated host? Which conflicts escape simple content checks?
- **RQ3 — Allocation.** Under common limits on calls and sequential rounds and separate accuracy floors, when does signal-triggered review reduce worst-group false-claim adoption relative to static assignment?

We make four contributions.

1. **A question-based audit.** We link official evidence to 100/100 questions in the audit bank and specify separate denominators for rating mismatch and visible adoption. Evidence availability precedes human adjudication. Four-platform estimates: [TBD_REAL_RUN].
2. **A paired test of source grading.** In the fictional Winter100 corpus, a character-bigram dev-set self-check yields 54.25% balanced accuracy after editing. Under high-rated disguise, the grade-only selector B1 selects a true page in 0% of cases and the hybrid B3 in 32%, below the text-only B0 at 72%. These are page choices. Model-generated answer outcomes: [TBD_REAL_RUN].
3. **An external check on the signals.** We analyze 2,937 external records, separating passage discrimination, site factuality, and prompt profiles. Each comparison tests a different premise behind using a cheap signal to decide whether to inspect evidence.
4. **A decision boundary for additional review.** We compare static and conditional policies across 3,900 resource, caching, and decision-noise settings. The analysis identifies where their ranking reverses and tests whether the preferred policy still meets the accuracy constraints under perturbation.

The audit estimates the frequency of disagreement. The paired experiment tests the consequences of a specified grading pattern. The routing analysis uses separate development outcomes to price additional review. Translating a selection failure into a deployment decision requires knowing both how often the conflict occurs and whether review corrects it.

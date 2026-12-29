# 2. Related work

The relevant comparisons differ in what they hold fixed: a website, a retrieved set, a publisher, or a question with a verification budget. We use the [project inventory](../literature_and_standards/github_opensource_landscape.md) to identify observable inputs and outputs and the [study matrix](../literature_and_standards/related_work_matrix_template.md) to distinguish their denominators.

## 2.1 Search visibility and citation exposure

A publisher evaluating Generative Engine Optimization (GEO) can start with a page and ask where it appears. [GEO Optimizer Audit / Auriti-Labs/geo-optimizer-skill](https://github.com/Auriti-Labs/geo-optimizer-skill) examines crawlability, structured data, and content and supports citation sampling. [SamurAIGPT/geo-checker](https://github.com/SamurAIGPT/geo-checker) focuses on landing-page citations in AI search. [Wu-beining/generative-engine-optimization-research-hub](https://github.com/Wu-beining/generative-engine-optimization-research-hub) indexes research and benchmarks for locating primary studies. In studies of search manipulation [VERIFY], the critical comparison is whether a change in wording or placement alters visibility while factual content remains fixed. Changing the claim as well would confound exposure with the substance of the evidence.

Our sampling direction runs from question to answer to page. Starting from cited pages would exclude answers with no visible sources and obscure differences in citation coverage. Even among cited pages, the first citation describes prominence, whereas the full list defines the population for estimating mismatch. Section 4.1 preserves both observations.

## 2.2 Robust retrieval and the point of intervention

In retrieval-augmented generation (RAG), the same incorrect answer can arise from selecting poor evidence or from misreading good evidence. [sleeepeer/PoisonedRAG](https://github.com/sleeepeer/PoisonedRAG) examines generation under corpus contamination, while [samkorn/rag-poisoning-architecture-bench](https://github.com/samkorn/rag-poisoning-architecture-bench) compares architectures under contamination. [CyberScienceLab/CEG-RAG](https://github.com/CyberScienceLab/CEG-RAG) uses reranker signals to identify and replace suspect passages before generation. [olliematthews/poisoned-rag-defense](https://github.com/olliematthews/poisoned-rag-defense) explores a separate model check for conflict and risk. A comparison of these interventions [VERIFY] requires a common question and candidate set, an undefended comparator, and separate measures of false blocking and answer quality.

Winter100 narrows the intervention to page selection. A selector that discounts a commercial decoy may fail when the grade instead favors that decoy. A second distinction matters for routing: in the H group, inspecting authorship can expose a mismatch between publisher and host; in L, even correct attribution leaves the official claim in dispute. These groups belong to the separate development analysis in Section 3.2.

## 2.3 Publisher credibility and page-level evidence

[osome-iu/ChatGPT_domain_rating](https://github.com/osome-iu/ChatGPT_domain_rating) uses language models to assess news outlets. The two News-Media-Reliability projects illustrate distinct roles for a source label: [idiap/News-Media-Reliability](https://github.com/idiap/News-Media-Reliability) models relationships among outlets, whereas [ramybaly/News-Media-Reliability](https://github.com/ramybaly/News-Media-Reliability) supplies site-level factuality and bias labels. The unit of validation in source-grading studies [VERIFY] determines which inference is warranted. Agreement with a publisher label can coexist with an incorrect page on that publisher's site.

We treat the host grade as a proxy and assess each cited page against the question's scope and date. The conditional mismatch rate asks how often a favorable proxy overstates page quality. The overall rate also reflects how frequently such hosts appear. Neither rate identifies factual error without a separate claim check. Unresolved hosts enter sensitivity bounds rather than inheriting the grade of a similar domain.

## 2.4 Knowledge conflict, answer verification, and the cost of review

[zhaochen0110/conflictbank](https://github.com/zhaochen0110/conflictbank) examines responses to conflicting knowledge. [ParticleMedia/RAGTruth](https://github.com/ParticleMedia/RAGTruth) provides hallucination annotations for generated answers grounded in retrieved material. Together they motivate two independent questions: does a passage support the answer, and is the supported claim correct? A faithful paraphrase of a false deadline passes the first test and fails the second. Visible adoption further requires that the answer affirm the claim rather than quote it to correct it.

For budgeted verification [VERIFY], the relevant comparator is another feasible allocation of the same resources. Parallel passage checks can consume several calls in one round; a follow-up decision adds sequential work. Section 3.2 therefore constrains both quantities. It compares the larger of the two group-specific adoption rates across feasible policies, so a gain on commercial pages cannot conceal a larger residual risk on erroneous official pages.

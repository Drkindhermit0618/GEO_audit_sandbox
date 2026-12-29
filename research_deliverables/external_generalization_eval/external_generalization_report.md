# External generalization: offline baseline comparisons only

## 4. Design
We used 2,937 locally aligned records and 100 Winter100 questions, without generation or API calls. The two English tasks have different endpoints and are not pooled.

**ClashEval** (model_responses/gpt4 subset). For each question we ranked the supplied original and modified contexts by distinct shared lowercase ASCII alphanumeric tokens, ignoring answer fields and model outputs. Source identity is held constant by construction; no independent ratings are supplied. A separate review rule flags unequal multisets of numeric strings (including decimal, comma and colon separators).

**News-Media-Reliability** (EMNLP18). We predicted three-way site factuality, not bias or page truth. For each of 1,062 lowercased domain keys, we excluded all its rows before estimating global and final-domain-segment majority priors. Unseen segments use global majority. Unfiltered retrieval uses the closest other domain by positive character-trigram Jaccard before the final dot, otherwise global majority. Ties use lexical order; each neighbor votes its modal label. We flag disagreement among up to three positive neighbors. No article text is available: this is rating disagreement, not claim contradiction. Counts weight all 1,066 rows.

**Chinese profiles.** We retained repeated prompts (1,299 distinct FinEval strings in 1,321 rows) and counted trimmed query characters (nearest-rank quantiles), not evidence or answers. Lacking common difficulty labels, we counted cue families: Arabic digits after removing full Chinese-format dates, conditional/contrast markers, and explicit reasoning requests (exact patterns in eval_external.py). Bins 0/1/≥2 measure surface complexity only. PolicyBench level_3 is a split descriptor. Winter100 is counted once per question, not per document.

## 5. Descriptive results

|Topic|Pairs|Original wins|Ties|Modified wins|Numeric flags|
|---|---:|---:|---:|---:|---:|
|All|200|1|198|1|140|
|drugs|42|0|42|0|42|
|locations|27|1|25|1|0|
|names|32|0|32|0|0|
|news|28|0|28|0|27|
|records|38|0|38|0|38|
|years|33|0|33|0|33|

With uniform tie breaking, expected original selection was 50.0%. A source-only score cannot distinguish the two versions (200 ties; 50% expected under the same convention). Numeric disagreement flagged 70.0% of designated pairs; 0 had identical contexts. Of 60 misses, 59 were in names or locations; overlap tied on 58 misses. Example item prefixes: tie 495fc064f4fc, miss ad9235dbbc53, modified cba7a7ef1e2d. Flags identify differences, not which version is correct; without negative pairs we cannot estimate false alarms.

|Fact label|Rows|Majority correct|Suffix correct|Nearest correct|Flags|Errors flagged|
|---|---:|---:|---:|---:|---:|---:|
|All|1066|542|540|474|816|484|
|high|542|542|527|339|399|183|
|low|256|0|7|67|210|153|
|mixed|268|0|6|68|207|148|

Accuracy: majority 50.8% (macro recall 33.3%), prior 50.7% (macro recall 34.1%), nn 44.5% (macro recall 38.0%). Nearest retrieval fell back to majority on 43 rows. Disagreement caught 484/592 nearest-neighbor errors but also flagged 332 correct decisions. Retained coverage was 23.5%, with 56.8% conditional accuracy. Error examples (reference → prediction): unflagged 100percentfedup.com (low → high), flagged 680news.com (high → low). The suffix prior recovered only 13 of 524 low or mixed rows. Spelling is not a reliable proxy for factuality; even unflagged predictions include errors.

**Chinese comparison** (median characters and share with ≥2 cues): FinEval (n=1321, median 98, ≥2 cues 10.8%); PolicyBench (n=150, median 51, ≥2 cues 23.3%); cMedQA2 (n=100, median 23, ≥2 cues 1.0%); InsQABench (n=100, median 25, ≥2 cues 5.0%); Winter100 (n=100, median 54, ≥2 cues 5.0%). Multiple-choice finance, policy QA, medical prompts and insurance rights differ in format and coverage from Winter100 short answers; insurance is not a travel/technology match. The CSV includes four Winter100 strata plus a non-additive total. These unmatched samples illustrate limitations of lexical and source signals, not a language effect, defense transfer, answer adoption or live-platform performance.

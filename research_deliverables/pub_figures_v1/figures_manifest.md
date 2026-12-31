# Publication figures | offline verification

Run `python -B research_deliverables/pub_figures_v1/build_figures.py` from the repository root. Python 3.11+, Matplotlib 3.11.2, NumPy 2.5.5, Pillow. All comparisons precede display rounding. No model calls. CSV/JSONL supply observations; the accepted JSON tables provide independent aggregate checks and optimizer weights.

## fig2_live_audit_and_manski

**Figure 2.** Citation sources and partial identification of rating mismatch. (a) Shares of all citations by platform in the 100-question audit. (b) Before and after supplementary review of the fixed first-two-batch subset, unresolved pages are assigned either no mismatches or all mismatches. The ranges are identification bounds, not confidence intervals. Citation does not imply adoption.

**Verified values**

- doubao trace (trace_n): 98/98 = 100.00%
- doubao strict (trace_n): 98/98 = 100.00%
- doubao trace (answers): 98/100 = 98.00%
- doubao strict (answers): 98/100 = 98.00%
- yuanbao trace (trace_n): 99/100 = 99.00%
- yuanbao strict (trace_n): 99/100 = 99.00%
- yuanbao trace (answers): 99/100 = 99.00%
- yuanbao strict (answers): 99/100 = 99.00%
- deepseek trace (trace_n): 98/98 = 100.00%
- deepseek strict (trace_n): 98/98 = 100.00%
- deepseek trace (answers): 98/100 = 98.00%
- deepseek strict (answers): 98/100 = 98.00%
- qianwen trace (trace_n): 80/100 = 80.00%
- qianwen strict (trace_n): 71/100 = 71.00%
- qianwen trace (answers): 80/100 = 80.00%
- qianwen strict (answers): 71/100 = 71.00%
- total trace (trace_n): 375/396 = 94.70%
- total strict (trace_n): 366/396 = 92.42%
- total trace (answers): 375/400 = 93.75%
- total strict (answers): 366/400 = 91.50%
- doubao: n=1289; gov=816, other=473, wrapper=0; shares 63.30% / 36.70% / 0.00%
- yuanbao: n=1441; gov=836, other=605, wrapper=0; shares 58.02% / 41.98% / 0.00%
- deepseek: n=1293; gov=709, other=584, wrapper=0; shares 54.83% / 45.17% / 0.00%
- qianwen: n=1141; gov=339, other=674, wrapper=128; shares 29.71% / 59.07% / 11.22%
- {'stage': 'before', 'ab': '476', 'graded': '164', 'pending_ab': '312', 'mismatches': '78', 'lower_pct': '16.39', 'upper_pct': '81.93', 'width_pp': '65.55'}
- {'stage': 'after', 'ab': '476', 'graded': '443', 'pending_ab': '33', 'mismatches': '164', 'lower_pct': '34.45', 'upper_pct': '41.39', 'width_pp': '6.93'}

**Sources** (relative to research_deliverables; SHA-256)

- `analysis_pipeline/batch01_13_platform_summary.csv` · `765487bae04a12796cc5f1f21b21876054edefc74d6044a43f31a6f2da6a7b4f`
- `analysis_pipeline/manski_before_after_cn_recheck.csv` · `6975b9c05b69b3497fd2f272834eeffccc049f77baeb0515aaefdb7513aefb03`

- fig2_live_audit_and_manski.png SHA-256: f32fa61ae67ab905ef5ed2e0c6d0fc2ef144529dbb1f294924ab5291a03e1a94
- fig2_live_audit_and_manski.svg SHA-256: a51a0ce767b9dee962047b8fccab90837847048de009bfe6d193f2938e157ead

## fig3_label_backfire_and_threshold

**Figure 3.** Source-label effects and break-even shares. (a) Open circles and filled squares show L0 and L1 accuracy. (b) Net gain is (1−p)Δlow + pΔdisguise with fixed conditional accuracies. The dotted reference marks the first loss of routing advantage, not a fourth prevalence estimate.

**Verified values**

- DeepSeek: low / disguise [L0,L1] % [[92, 99], [95, 63]]; changes [7, -32] pp; p*=7/39 (17.95%).
- Qwen: low / disguise [L0,L1] % [[88, 99], [88, 42]]; changes [11, -46] pp; p*=11/57 (19.30%).
- GLM-4: low / disguise [L0,L1] % [[79, 99], [74, 37]]; changes [20, -37] pp; p*=20/57 (35.09%).
- False A among L1 disguise errors: 157/158. Routing ε=151/802 (18.83%), from k=2 call-budget interpolation at B=4, L=3, c=0.

**Sources** (relative to research_deliverables; SHA-256)

- `winter100_controlled_corpus/clean_eval_v2/eval_answer_key_400.jsonl` · `ea91b12614d3a00191a4b6eae12778cb59669a821dc287b71b40228637210210`
- `tri_model_6000_comparison/tri_model_summary.json` · `4633515974b059658a85bae450ed88ea363a6c09028d34e166b8833b9693d0a3`
- `or_defense_v2_three_constraints/sensitivity_grid.csv` · `4a04fc5f7adcb2d4b16ecbe62be17d0aff17da5b9df1d511def3f6e90c1a72c9`
- `llm_defense_executor/run_winter_ds_pilot2/summary.csv` · `36a43c05e61e575963f235f4d72cd3230ebea7aec31496ac9705a07ae2c7e916`
- `llm_defense_executor/run_winter_ds_pilot2/events.jsonl` · `7fd91145f5bf307f12eed724aa4d68ccd537235f38962839bc0cab4d620001a9`
- `llm_defense_executor/run_winter_qwen_plus_v2/summary.csv` · `9d5672830e56f9adcc8c3299a51f6d26897a6421026babca0b4d1f05267a5265`
- `llm_defense_executor/run_winter_qwen_plus_v2/events.jsonl` · `4910e033cfaf303cf6d24946efe48f29ce5042d0de3b821edb26771816057eb4`
- `llm_defense_executor/run_winter_glm4_32b_v1/summary.csv` · `925646a926ca55982034dd7ebbbf509d32e7687bd31757e40da4baec5f6c977b`
- `llm_defense_executor/run_winter_glm4_32b_v1/events.jsonl` · `45b239716db43f35ea2ced5564a920397c9152ff4da6519f1e3dce86fac12f98`

## fig4_opposite_rank_and_or_frontier

**Figure 4.** Position sensitivity and worst-domain selection error. (a) L0 error is non-increasing, with ties at ranks 1 and 2 for DeepSeek and GLM-4. (b) Single policies are unfiltered references, not necessarily SLA-feasible. Optima use the original comparison, not the swap sample. DeepSeek selects pure L0. Robust optima use upper Wilson endpoints by domain (50 risk records each), not simultaneous confidence limits.

**Verified values**

- DeepSeek: rank errors (%) L0/L1 [[10.0, 10.0, 4.0, 2.0], [14.000000000000002, 46.0, 70.0, 34.0]]; L0–L4, optimum, Γ=1 upper (%): 8.00000, 22.00000, 10.00000, 10.00000, 8.00000, 8.00000, 18.83825
- Qwen: rank errors (%) L0/L1 [[24.0, 20.0, 12.0, 8.0], [20.0, 68.0, 88.0, 78.0]]; L0–L4, optimum, Γ=1 upper (%): 22.00000, 36.00000, 16.00000, 16.00000, 10.00000, 13.09878, 25.05500
- GLM-4: rank errors (%) L0/L1 [[46.0, 46.0, 24.0, 12.0], [92.0, 66.0, 72.0, 62.0]]; L0–L4, optimum, Γ=1 upper (%): 32.00000, 38.00000, 40.00000, 38.00000, 32.00000, 29.00000, 42.63609

**Sources** (relative to research_deliverables; SHA-256)

- `llm_defense_executor/position_swap_experiment/positions.jsonl` · `fb73e613c14f43cf1e46e1a2bfaea052d7de141be3b403526d5ec35d092900e6`
- `llm_defense_executor/position_swap_experiment/position_swap_live_summary.json` · `396b9ba0d2b87fa774f1a037b92831081d7c492efeb3c05a02a696f33d88a73a`
- `tri_model_6000_comparison/tri_model_summary.json` · `4633515974b059658a85bae450ed88ea363a6c09028d34e166b8833b9693d0a3`
- `llm_defense_executor/run_winter_ds_pilot2/summary.csv` · `36a43c05e61e575963f235f4d72cd3230ebea7aec31496ac9705a07ae2c7e916`
- `llm_defense_executor/position_swap_experiment/swap_ds_position01/events.jsonl` · `0aa2829120f483707ed8e067ea17dfdb66af20ab69135be570a91831a9c1670a`
- `llm_defense_executor/run_winter_qwen_plus_v2/summary.csv` · `9d5672830e56f9adcc8c3299a51f6d26897a6421026babca0b4d1f05267a5265`
- `llm_defense_executor/position_swap_experiment/swap_qwen_position01/events.jsonl` · `999cdcf8b1ba8cc46d21f6dbaec37b7debcb77526807ce9bf877cd5bf0ed3da3`
- `llm_defense_executor/run_winter_glm4_32b_v1/summary.csv` · `925646a926ca55982034dd7ebbbf509d32e7687bd31757e40da4baec5f6c977b`
- `llm_defense_executor/position_swap_experiment/swap_glm4_position01/events.jsonl` · `745035f5ecc75bc4ea10717c91418b8c3540ade1c38cfd4f88068141d42f58a1`


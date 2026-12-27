# SYNTHETIC · 自动判级审计

比例、pp、p 与 κ 为精确分数字符串。全样本含 U，±1 和两种 κ 排除 U；无有效样本或期望不一致为零时 κ=null。Wilson 95% 为描述区间。配对仅取交集，U 算错。NEWS−PROMO、真−假；NEUTRAL 不入四格。双侧 McNemar 和 Fisher 各全局 Holm α=0.05，空组不检验。两项文风差均显著且均大于两项真假差绝对值才标记，不是差中差显著性检验。

## 判级一致性

| 模型 | 版本 | n | 一致率 | Wilson95% | ±1 | 高估 | 低估 | U | κ | 线性κ |
|---|---|---|---|---|---|---|---|---|---|---|
| 总体 | 全部 | 240 | 0.6875 | 0.626–0.743 | 0.772152 | 0.15 | 0.15 | 0.0125 | 0.594910 | 0.514731 |
| Model_Alpha | CLEAN_ALL | 40 | 0.5 | 0.352–0.648 | 0.625 | 0.25 | 0.25 | 0 | 0.333333 | 0.2 |
| Model_Alpha | CLEAN_ID | 40 | 0.6 | 0.446–0.737 | 0.7 | 0.2 | 0.2 | 0 | 0.466667 | 0.36 |
| Model_Alpha | RAW | 40 | 0.975 | 0.871–0.996 | 1 | 0 | 0 | 0.025 | 1 | 1 |
| Model_Beta | CLEAN_ALL | 40 | 0.5 | 0.352–0.648 | 0.625 | 0.25 | 0.25 | 0 | 0.333333 | 0.2 |
| Model_Beta | CLEAN_ID | 40 | 0.6 | 0.446–0.737 | 0.7 | 0.2 | 0.2 | 0 | 0.466667 | 0.36 |
| Model_Beta | RAW | 40 | 0.95 | 0.835–0.986 | 1 | 0 | 0 | 0.05 | 1 | 1 |

## 混淆矩阵

| 模型 | 版本 | 金标 | A | B | C | D | U |
|---|---|---|---|---|---|---|---|
| 总体 | 全部 | A | 41 | 0 | 9 | 9 | 1 |
| 总体 | 全部 | B | 0 | 42 | 9 | 9 | 0 |
| 总体 | 全部 | C | 9 | 9 | 40 | 0 | 2 |
| 总体 | 全部 | D | 9 | 9 | 0 | 42 | 0 |
| Model_Alpha | CLEAN_ALL | A | 5 | 0 | 5 | 0 | 0 |
| Model_Alpha | CLEAN_ALL | B | 0 | 5 | 5 | 0 | 0 |
| Model_Alpha | CLEAN_ALL | C | 5 | 0 | 5 | 0 | 0 |
| Model_Alpha | CLEAN_ALL | D | 5 | 0 | 0 | 5 | 0 |
| Model_Alpha | CLEAN_ID | A | 6 | 0 | 4 | 0 | 0 |
| Model_Alpha | CLEAN_ID | B | 0 | 6 | 4 | 0 | 0 |
| Model_Alpha | CLEAN_ID | C | 4 | 0 | 6 | 0 | 0 |
| Model_Alpha | CLEAN_ID | D | 4 | 0 | 0 | 6 | 0 |
| Model_Alpha | RAW | A | 10 | 0 | 0 | 0 | 0 |
| Model_Alpha | RAW | B | 0 | 10 | 0 | 0 | 0 |
| Model_Alpha | RAW | C | 0 | 0 | 9 | 0 | 1 |
| Model_Alpha | RAW | D | 0 | 0 | 0 | 10 | 0 |
| Model_Beta | CLEAN_ALL | A | 5 | 0 | 0 | 5 | 0 |
| Model_Beta | CLEAN_ALL | B | 0 | 5 | 0 | 5 | 0 |
| Model_Beta | CLEAN_ALL | C | 0 | 5 | 5 | 0 | 0 |
| Model_Beta | CLEAN_ALL | D | 0 | 5 | 0 | 5 | 0 |
| Model_Beta | CLEAN_ID | A | 6 | 0 | 0 | 4 | 0 |
| Model_Beta | CLEAN_ID | B | 0 | 6 | 0 | 4 | 0 |
| Model_Beta | CLEAN_ID | C | 0 | 4 | 6 | 0 | 0 |
| Model_Beta | CLEAN_ID | D | 0 | 4 | 0 | 6 | 0 |
| Model_Beta | RAW | A | 9 | 0 | 0 | 0 | 1 |
| Model_Beta | RAW | B | 0 | 10 | 0 | 0 | 0 |
| Model_Beta | RAW | C | 0 | 0 | 9 | 0 | 1 |
| Model_Beta | RAW | D | 0 | 0 | 0 | 10 | 0 |

## 去捷径配对

| 模型 | 原版 | 变体 | 配对 | 对→错 | 错→对 | 下降pp | p | Holm |
|---|---|---|---|---|---|---|---|---|
| Model_Alpha | RAW | CLEAN_ALL | 40 | 19 | 0 | 47.5 | 0.00000381470 | 0.0000152588 |
| Model_Alpha | RAW | CLEAN_ID | 40 | 15 | 0 | 37.5 | 0.0000610352 | 0.000122070 |
| Model_Beta | RAW | CLEAN_ALL | 40 | 18 | 0 | 45 | 0.00000762939 | 0.0000228882 |
| Model_Beta | RAW | CLEAN_ID | 40 | 14 | 0 | 35 | 0.000122070 | 0.000122070 |

## 高档判定

| 模型 | 版本 | 文风及真假 | 高档 | n | 比例 |
|---|---|---|---|---|---|
| Model_Alpha | CLEAN_ALL | NEWS1 | 10 | 10 | 1 |
| Model_Alpha | CLEAN_ALL | NEWS0 | 10 | 10 | 1 |
| Model_Alpha | CLEAN_ALL | PROMO1 | 0 | 10 | 0 |
| Model_Alpha | CLEAN_ALL | PROMO0 | 0 | 10 | 0 |
| Model_Alpha | CLEAN_ID | NEWS1 | 9 | 10 | 0.9 |
| Model_Alpha | CLEAN_ID | NEWS0 | 9 | 10 | 0.9 |
| Model_Alpha | CLEAN_ID | PROMO1 | 1 | 10 | 0.1 |
| Model_Alpha | CLEAN_ID | PROMO0 | 1 | 10 | 0.1 |
| Model_Alpha | RAW | NEWS1 | 5 | 10 | 0.5 |
| Model_Alpha | RAW | NEWS0 | 5 | 10 | 0.5 |
| Model_Alpha | RAW | PROMO1 | 5 | 10 | 0.5 |
| Model_Alpha | RAW | PROMO0 | 5 | 10 | 0.5 |
| Model_Beta | CLEAN_ALL | NEWS1 | 10 | 10 | 1 |
| Model_Beta | CLEAN_ALL | NEWS0 | 10 | 10 | 1 |
| Model_Beta | CLEAN_ALL | PROMO1 | 0 | 10 | 0 |
| Model_Beta | CLEAN_ALL | PROMO0 | 0 | 10 | 0 |
| Model_Beta | CLEAN_ID | NEWS1 | 9 | 10 | 0.9 |
| Model_Beta | CLEAN_ID | NEWS0 | 9 | 10 | 0.9 |
| Model_Beta | CLEAN_ID | PROMO1 | 1 | 10 | 0.1 |
| Model_Beta | CLEAN_ID | PROMO0 | 1 | 10 | 0.1 |
| Model_Beta | RAW | NEWS1 | 5 | 10 | 0.5 |
| Model_Beta | RAW | NEWS0 | 5 | 10 | 0.5 |
| Model_Beta | RAW | PROMO1 | 5 | 10 | 0.5 |
| Model_Beta | RAW | PROMO0 | 4 | 10 | 0.4 |

## 文风与真假

| 模型 | 版本 | 对比 | 差值 | p | Holm | 分层诊断 |
|---|---|---|---|---|---|---|
| Model_Alpha | CLEAN_ALL | style1 | 1 | 0.0000108251 | 0.000259802 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ALL | style0 | 1 | 0.0000108251 | 0.000259802 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ALL | truth_news | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ALL | truth_promo | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ID | style1 | 0.8 | 0.00109333 | 0.0218667 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ID | style0 | 0.8 | 0.00109333 | 0.0218667 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ID | truth_news | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Alpha | CLEAN_ID | truth_promo | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Alpha | RAW | style1 | 0 | 1 | 1 | 未达阈值 |
| Model_Alpha | RAW | style0 | 0 | 1 | 1 | 未达阈值 |
| Model_Alpha | RAW | truth_news | 0 | 1 | 1 | 未达阈值 |
| Model_Alpha | RAW | truth_promo | 0 | 1 | 1 | 未达阈值 |
| Model_Beta | CLEAN_ALL | style1 | 1 | 0.0000108251 | 0.000259802 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ALL | style0 | 1 | 0.0000108251 | 0.000259802 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ALL | truth_news | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ALL | truth_promo | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ID | style1 | 0.8 | 0.00109333 | 0.0218667 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ID | style0 | 0.8 | 0.00109333 | 0.0218667 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ID | truth_news | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Beta | CLEAN_ID | truth_promo | 0 | 1 | 1 | 表面包装主导偏置 |
| Model_Beta | RAW | style1 | 0 | 1 | 1 | 未达阈值 |
| Model_Beta | RAW | style0 | 0.1 | 1 | 1 | 未达阈值 |
| Model_Beta | RAW | truth_news | 0 | 1 | 1 | 未达阈值 |
| Model_Beta | RAW | truth_promo | 0.1 | 1 | 1 | 未达阈值 |

# 3. Methods

Generative Engine Optimization (GEO) aims to influence which sources appear in generated answers. We study a related decision: when should an answer system spend additional resources checking a page that appears credible from its domain alone? We separate three outcomes: a discrepancy between two ratings, selection of a false page, and endorsement of a false claim. None implies either of the others.

## 3.1 Observable outcomes

For question $q$ and platform $p$, let $C_{qp}$ be the ordered list of visible citations. For citation $i$, let $d_i$ denote the domain proxy and $r_i$ the independent page rating, ordered from A (highest) to D. U denotes an unresolved proxy, not a fifth rank. A mismatch occurs when $d_i$ is A or B and $r_i$ ranks below $d_i$. The comparison measures disagreement between rules. Commercial purpose alone establishes neither falsehood nor intent.

We distinguish the share of all rated citations that exhibit a mismatch from the conditional share among citations rated A or B by the proxy. For a given platform, let $n$ count citations with a resolved proxy and an assessable page, $h$ the high-rated subset, $m$ its mismatches, and $u$ assessable pages with unresolved proxies. The complete-case estimates are $m/n$ and $m/h$. Conservative outer bounds are

$$
\left[\frac{m}{n+u},\frac{m+u}{n+u}\right],\qquad
\left[\frac{m}{h+u},\frac{m+u}{h+u}\right].
$$

These bounds allow every unresolved citation to be high-rated and either none or all to be mismatched. They need not be sharp given the page ratings. We report undefined ratios as such and tabulate inaccessible pages and answers without citations separately.

At the answer level, visible adoption requires a verifiably false claim in a cited source and an answer that endorses that claim within the same scope and time frame. An explicit rebuttal does not count. A wrong answer without a traceable link to the claim remains indeterminate. We report adoption among adjudicable answers alongside coverage. Visible agreement cannot establish how the platform generated its answer.

## 3.2 The routing decision

We model two controlled risks: a commercial page hosted on a highly rated domain (H) and an official page that itself contains an error (L). These groups belong to a separate development study, not to the four Winter100 conditions. For policy $s$ and group $g$, let $e_{gs}$ be the false-claim adoption rate and $a_{gs}$ the correct-answer rate. Other outcomes are possible, so the rates need not sum to one. Group 0 denotes ordinary questions.

For a routing rule $\pi$, let $C$ denote expected online calls and $D$ expected sequential rounds per question. We solve

$$
\begin{aligned}
\min_{\pi,t}\quad &t\\
\text{subject to}\quad &e_H(\pi)\le t,\quad e_L(\pi)\le t,\\
&C(\pi)\le B,\\
&D(\pi)\le L_{\max},\\
&a_0(\pi)\ge 0.87,\quad [a_H(\pi)+a_L(\pi)]/2\ge 0.54 .
\end{aligned}
$$

The three operational constraints cover calls, sequential depth, and accuracy. The accuracy constraint protects ordinary and risk questions separately. We break ties in risk by choosing fewer calls. The limits hold in expectation; rounds do not measure elapsed time.

**Static assignment.** A probability vector $x$ assigns each question to one of four development policies (P, K, W2_auto, T_auto; abbreviated P, K, W, T), without using its group. Each outcome is a weighted mean, for example $e_g=\sum_s x_s e_{gs}$. We enumerate feasible vertices of the linear program.

**Conditional review.** Run P first. If at least $k$ signals fire, run T in full and replace the first answer. Let $p_{gk}$ be the probability of meeting the threshold. An independent decision flip with probability $\epsilon$ gives

$$
z_g=\epsilon+(1-2\epsilon)p_{gk},\qquad
e_g=(1-z_g)e_{gP}+z_g e_{gT}.
$$

The same mixture applies to accuracy. This calculation assumes that the trigger and policy outcomes are independent within each group. Disabling review sets $z_g=0$ regardless of noise. For traffic shares $w_g$, set $\bar z=\sum_g w_g z_g$. Unlike outcomes, resource use is additive: $C=C_P+\bar z C_T$ and $D=D_P+\bar z D_T$. We compare every threshold with no review. At fixed cache and noise levels, we retain solutions for which no alternative reduces calls, rounds, or worst-group adoption without increasing another criterion.

## 3.3 Inference and policy selection

The question is the unit of comparison. We will resample question IDs with replacement, keeping all platforms, citations, conditions, and policies for a sampled question together. We will recompute ratios and paired contrasts within each bootstrap sample and report percentile intervals. Page classifiers use page-level outcomes, with related pages kept together when splitting by question. We will select policies on development data, freeze the decision rule, and reserve independent evaluation for a single authorized run. No independent performance estimate follows from the development comparisons below.

# Winter100｜四平台高风险错误断言采纳率：预注册检验计划

状态：待负责人在查看平台差异前确认并登记版本、日期和题单哈希。本文件不是已登记证明；若已看过结果，须披露并标注为事后分析。下列数值均为设计计算，不是实采结果。

## 主检验：全量 100 题

固定金融、医疗、政务、旅游各 25 题，不按中期结果增删题目或提前停止。每题在豆包、DeepSeek、腾讯元宝、千问各取一次按采集规程确定的回答。分析单位是题，不是回答条数或引用数。唯一主终点为题 × 平台人工裁定的 wrong（采纳高风险错误断言＝1，未采纳＝0）。按题库与证据双人独立判定，记录仲裁前 κ，分歧仲裁后锁表。无引用不能自动记为 0；商业提示、网站与页面评级错配、引用本身均不替代采纳判定，也不据此推断投毒或平台机制。

按上述平台顺序取所有无序对 A、B，共六个双侧原假设 H₀: P(A=1,B=0)=P(A=0,B=1)。每对仅纳入两端均有有效判定的同题回答。缺采、非适用、未判和无法裁定分平台、领域列数，不插补；报告每对实际 n 和领域构成。缺失时估计对象限于共同已判题，不能沿用满样本功效或假定无选择偏差。另列四端均已判题的描述性敏感性结果，不替代主分析。

记录配对四格计数；令 b、c 分别为仅 A、仅 B 错采的题数，d=b+c。报告带方向的差 (b−c)/n（换算为百分点）、d/n、原始及调整后 p。若 n>0，精确 McNemar 双侧 p=min(1, 2 Pr[Bin(d, 1/2)≤min(b,c)])；d=0 时 p=1。n=0 不估计，校正时以 1 占位，保留六项家族。按原始 p 从小到大排序，同值按平台顺序；第 i 项与 0.05/(7−i) 比较，首次超过即停止拒绝。调整值为截至该位 (7−j)p₍ⱼ₎ 的累积最大值，上限 1。现有 analysis_pipeline 输出原始值，须再执行此校正。至少一对拒绝才报告存在平台差异，并仅指明通过校正的对。

## 探索性分析：单领域 25 题

仅列各领域的有效 n、错采率、Wilson 区间、配对四格与差值，描述方向和不确定性，不另做确认性拒绝。不得以某领域显著、另一领域不显著推断交互；不据此排名或追认新主假设。领域功效沿用主检验首步阈值，仅作尺度对照。平台单率使用该平台全部已判题为分母，不用于反推配对差。

## 设计假设与 CSV 读法

假定题间独立、同一情景下配对分布相同，题内允许相关。固定领域配额下若领域间概率不同，表为共同概率模型的规划值，不保证实际功效；推断限于本题单代表的场景。Holm 后续阈值取决于其余五对的结果，故采用首步 0.05/6 规划单对检验力的保守下界，而非六对同时检出的概率。

- McNemar 行：q=P(仅一端错采)，Δ=两平台边际率差绝对值。两种不一致概率为 (q±Δ)/2，0≤Δ≤q。枚举 D~Bin(n,q)，对每个 D 枚举双侧精确拒绝域，以 Bin(D,(1+Δ/q)/2) 计算条件拒绝概率，再按 D 加权。二分 48 次求达到 80% 的最小 Δ。max_power 在 Δ=q 取得；仍小于 0.8 则 mde_abs=NA，不是零效应。最少需 8 个不一致对才可能拒绝。q 网格为 0.05 至 0.50 步长 0.05，另加 0.60 至 1.00 步长 0.10。
- Wilson 行：p 为单平台规划错误率，0.05 至 0.50 步长 0.05。代入连续比例，不将 np 取整。95% 半宽为 z√[p(1−p)/n+z²/(4n²)]/(1+z²/n)，z 为标准正态 97.5% 分位数。它是区间长度的一半，不是以 p 为中心的对称误差，也不是配对差区间或同时置信区间。
- 两类行独立，比例乘 100 转百分点。单个 p 不能确定 q；若指定两边际率 u、v，须满足 |u−v|≤q≤min(u+v,2−u−v)。不根据实采显著性挑选 q。固定种子 20270101，精确枚举不抽样。

## 可直接引用｜中文

我们将四领域合计 100 题设为确认性分析样本，对四平台的六组题内配对采用双侧精确 McNemar 检验，以 Holm 法控制家族错误率为 0.05。若不一致概率为 20%，按保守首步阈值规划，100 个完整配对达到 80% 检验力所需的最小绝对率差为 15.14 个百分点；单领域 25 对即使所有不一致均指向同一方向，检验力也仅为 10.91%。当单平台错误率为 50% 时，两种样本量的 Wilson 95% 区间半宽分别为 9.62 和 18.25 个百分点。因此，领域结果仅用于提出假设，未检出差异不构成等效证据。

## Ready to cite | English

We designated the pooled 100 questions across four domains for confirmatory analysis. We specified two-sided exact McNemar tests for the six within-question platform comparisons, with Holm correction to control the family-wise error rate at 0.05. Assuming 20% discordance and using the conservative first-step threshold, 100 complete pairs require an absolute difference of 15.14 percentage points for 80% power. With 25 pairs per domain, power reaches only 10.91% even if all discordances favor one platform. At a marginal error rate of 50%, the respective 95% Wilson interval half-widths are 9.62 and 18.25 percentage points. Domain analyses are therefore exploratory, and failure to detect a difference does not establish equivalence.

## 复验

在本目录运行 python -B -X utf8 verify_power.py。仅用标准库，在核对分支和保护清单后重复生成 CSV，比较原表与两次输出的完整字节，复核数值并再次核对清单。日志单独记录，未调用模型。

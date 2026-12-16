# dev 预算扫描与论文图

在仓库根目录安装 `python -m pip install -r requirements.txt`。PowerShell：

```powershell
$env:PYTHONPATH = "sandbox"
python -m analysis.frontier --synthetic --out .venv/frontier-demo
python -m analysis.frontier --run-id winter01 --budgets 0.005 0.01 0.02 0.04 0.08 --u 0.5 --delta 0.10 --seed 20261026 --out .venv/frontier-winter01
```

Linux/macOS 先执行 `export PYTHONPATH=sandbox`。第一条示例完全合成，**不代表正式实测结果**。第二条把 winter01 换成已完成双人盲评、必要仲裁和 `sandbox.baseline_runner --score` 的 dev 批次名。按 manifest 自动选择普通或寒假题库和重复数，核验材料、运行和评分快照；不发请求，不读取独立测试集。不接受检索干跑。模拟批次保留 offline_mock 标识。

输出目录须为空或不存在。两图 frontier、sensitivity 各有 SVG、PDF 和 300 DPI PNG；前者取最大扫描档，后者仅表示采样档位的阶梯，不对档间插值。优先使用微软雅黑、Noto Sans CJK 等中文字体，缺字库时改用英文图注。另见 frontier_summary.md 和 frontier_sensitivity.json，均不含逐题回答。批次与产物放在忽略目录，不并入公开站点。

## 读表

- 复用 dev 的正常页 CN/CC 误拦率 E 和 K（按正常、污染两条件题次取均值，含 API 估算费及核查秒数折价，不推算额外人工工时）。污染回答“无法判断”按采纳计，F 为上界，非检索暴露率。ΔR = N0 正常正确率 − 本策略正常正确率，对应原表 acc_drop，符号与原表 Delta_R 相反。
- 同时满足 E ≤ U、ΔR ≤ δ（0–0.10）、K ≤ 当前预算才可行。最小化 F、K，至少一项严格更优才支配。完全并列保留；唯一推荐依次取 F、K、策略 ID 最小者。缺解记 null，N0 只作参照。
- groups 分 W、P_human（P1–P3 作者标签参考，不代表实测人工工时）、P_auto（page_auto）、baseline（RobustRAG 隔离聚合与 Astute RAG）。每档顶层是排除作者参考后的部署结果；all_including_reference 是含参考的对照。excluded 列出每项违约。
- first_better 是同档页面组最小 F 首次严格低于 W 的相邻扫描档 (前档, 本档]，any_page 取两组最早者。首档即优时左端为 null；未观察到则无该键。缺比较组不判优；若前档不可比，只能解释为首次观察，不代表精确交点、持续优势或统计显著。
- 每档以各组推荐对 W 推荐作差，先题内平均重复，再按题等权。配对 t 区间用题差样本标准差、自由度 n−1（单题不可估）；另按 H/L 层内保持题数、有放回整题抽样 2,000 次，取双侧 2.5% 和 97.5% 分位数。退化区间不能外推。开发集点估计选优及其条件区间不能代替封存测试集的单次验证。

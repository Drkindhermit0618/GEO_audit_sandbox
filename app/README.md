# app — 明理杯校赛交互式演示前端

用于竞赛现场演示“信源评级错配实时审计 → H/L 受控金融沙盒防御对比 → 三约束帕累托选优边界”。

- 业务逻辑层（`app/logic.py`）直接复用仓库内真实的 `pilot/domain_map.csv`（218 条规则）、`analysis/pilot/domains.py` 与 `sandbox/sandbox/baselines.py`，**无需 API Key 即可离线运行演示**。
- Tab 3 中的候选点明确标注为“示意参数空间”，用于演示三约束筛选机制，与真实实验数据严格区分。

## 启动方式

```bash
python3 -m pip install streamlit
streamlit run app/demo.py
```

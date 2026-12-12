@AGENTS.md

## 2027 大创 / 明理杯 · 4 人团队操作补充

1. **统一测试与验证命令**：
   - 运行全部单元测试：`make test`（覆盖 `analysis/tests`、`sandbox/tests`、`collector/tests` 与 `app/tests`）。
   - 仅复现申报基线快照：在单独克隆中检出 `v0.1-minglibei-submission`，按当时说明运行（无 Makefile）。
2. **改动与审查流程**：
   - 新增模块或重构代码后，先保证 `make test` 全绿且不破坏 `sandbox/ACCEPTANCE.md` 中的受保护资产。
   - 将改动清单、关键接口与风险点整理进 `docs/codex-review-pack.md`，交由 **Codex** 执行独立审查（按 P0/P1/P2 分级），确认无 P0/P1 阻断项后再合入 `main`。
3. **费用与运行约束**：
   - 沙盒调用真实 LLM API 前必须先跑 `plan` 预估费用，优先在半价时段执行批量实验；单元测试一律使用本地 mock / 注入传输层，不得依赖外网或消耗 API 额度。
4. **历史文档说明**：
   - 早期申报阶段的过程稿与审查记录已归档至 `docs/archive/`，仅作历史溯源参考，不再作为当前开发口径。

# 第 28 套｜寒假离线总巡检 v2

**GO · SYNTHETIC_REHEARSAL / GRAND_FLEET_GATE_V2**

总绿灯仅代表 37 套寒假开跑前离线工具链与合成演练通过，不代表四平台 2,160 条引用或 Winter100 已采集，也不代表真实留出集实测。A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。

## 验收结论

- 分支 exp/winter100-dev，HEAD 5a874e2abc4d2979ba6134f77685cfbebbc000ce。本包独立新增，未提交。CPython 3.12.14，Windows，标准库。
- 37 个入口 1,298/1,298，失败 0，跳过 0。原 30 套 876 项（含父级 verify_p1.py 33/33，socket.events: 0），总巡检 v1 49 项，第五课 184 项，后续三包 189 项。本包 66/66 单列。嵌套回归不重复计数。
- 保护 620 文件、既有父目录 477 文件。开发前→验收前、验收前→验收后、开发前→验收后三组 [删除, 新增, 变化] 均为 [0, 0, 0]。递归前排除本批三包与封存目录。
- 六包 summary 与 manifest 配对验证 6/6：核对基线、产物字节和哈希，按各自序列化规则移除 self_sha256 后重算。分级归属见各摘要 standard 或 notice，不要求所有清单重复该字段。图规用 boundary；论断包标错例不作结论，降级包的 real_holdout 是合成条件。未访问真实留出数据。
- 重复 build 返回 2，合法 --force、verify 返回 0。追加/缺件 × 5 文件 × 4 入口共 40 次返回 2，拒绝前后内容相同。dry-run 无删除，实际回滚保留 note.txt 和 other.bin，重建 5/5 原字节及 SHA-256 一致。HTML 无脚本、无外链，default-src 'none'。
- 首次调试误用旧启动文件名，修正后沙箱内硬链接因 WinError 5 失败。沙箱内 7 套受影响（1,291/1,298），原日志保留在合流记录，不计为通过。获准后在沙箱外复跑整套，hardlink REAL；符号链接实测被系统拒绝，symlink WinError 1314 SIMULATED（lstat 模拟重解析点，不算真实符号链接通过）。
- socket_events=0、api_calls=0、¥0.00。CPython 审计钩子拦截 socket、urllib、http.client，子进程只用许可环境；这是固定脚本的离线检查，不是操作系统安全边界。无 .pyc 或临时镜像残留。

## 复现（本包目录，PowerShell，单写者）

```powershell
$env:PYTHONHASHSEED='0'
python -B -X utf8 acceptance.py
python -B -X utf8 cli.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
python -B -X utf8 cli.py build --force
```

acceptance.py 调用 fleet_v2_runner.py 的 scan，逐入口在本包随机目录复制并回读校验，完成后清理。隔离与夹具选择沿用并适配 grand_fleet_gate_kit 的 guard、registry、fleet_runner。全量实跑生成 verified_fleet.json；CLI 校验此固定回执、当前基线与六包证据后发布，不重复运行整套。--force 对相同字节幂等，不修复篡改。完整命令、退出码、早期失败和回读记录见 grand_fleet_v2_verification.log。

## UTF-8 回读（相对本包）

路径 | 字节 | SHA-256 | 首行
---|---:|---|---
`acceptance.py` | 4820 | `3bea1e4547c81c49170a969d14a5c32c8de09960a86381ef43b6e5b1bd77c8a7` | `"""Single-writer end-to-end offline acceptance, including fresh 37-suite scan."""`
`baseline.json` | 139477 | `65d79b420a5ae5883d67e08c411bd498009d4c8abb034cc08c6e0f45c443b5c6` | `{`
`cli.py` | 3103 | `8e116dea0b796375a65d73b63493f1818f891688cfc301ef2cbf0aaaf847acdb` | `"""Publish only a validated, pinned fleet run. Single writer."""`
`cross_kit_audit.py` | 3234 | `c7d18080520b5bde6d2729daa09db466dc998848ab4a4735fb924750bed9a8ee` | `"""Audit the six pinned evidence formats, not illustrative rejected claims."""`
`example/out/fleet_v2_manifest.json` | 972 | `97a3c1b86e32ef19a5f4107c00c8166c91dcff0bd1c110f1dc029059b88f9af9` | `{`
`example/out/fleet_v2_report.html` | 2638 | `dccc08a7935a0a9f91652633ca3beae73c3b7943fc40ec0ff109f86b8b2222d8` | `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">`
`example/out/fleet_v2_report.md` | 1470 | `f08c3d8ab59f0dcc3ac4865549c80c3b280cbf6451a0a8bbf8ce7f5f6bbdbf6a` | `# 寒假离线总巡检 v2 · 37/37 · 1,298/1,298`
`example/out/fleet_v2_summary.json` | 9177 | `cf41657f8f8e9fb4ac64d3df55845bc08b8c1e444179e2b911075a926055a581` | `{`
`example/out/fleet_v2_table.tex` | 1594 | `ada9cc2e28ead01945cbbd55c2f33c173c70f63119adfc98b7ed4aa1e782116b` | `% SYNTHETIC_REHEARSAL / GRAND_FLEET_GATE_V2`
`fleet_v2_runner.py` | 3940 | `7e1432f18d8f963072b082ffd8be592e68cbf8c3868a62d811735c9528381cc9` | `"""Isolated real top-level tests, with timings only in stderr."""`
`inventory.py` | 2651 | `2725c56ea3299cbdf1720b4b01d01bc51a8d8baef60682d4a546eaf1fc72cf75` | `"""Pinned pre-development inventory."""`
`isolation.py` | 7550 | `c263c59d516a6c00c77140748de78e2889192b8fb39fce9462d3b56b8867bdaf` | `"""Single writer. CPython tripwire for trusted, pinned scripts, not an OS jail."""`
`rollback.py` | 146 | `88ccd3e55cd00ceacffb9f9cbeb9886249dd51ed8d0a0802963c630285396b89` | `"""Remove only five byte-verified outputs."""`
`snapshot.py` | 1338 | `6c591be513a6577a8495649a087470f0dfe1786a4b1b288219526c919d161771` | `import os,sys,stat,json,hashlib`
`test_fleet_v2_gate.py` | 4532 | `60a0c7d671acd0695989550a499f3d336aac4ff86eb4ddca3c3db8875ca1816c` | `"""Regression checks on product copies, never on source suites."""`
`verified_fleet.json` | 9177 | `cf41657f8f8e9fb4ac64d3df55845bc08b8c1e444179e2b911075a926055a581` | `{`

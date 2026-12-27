# 第 19 套｜三柱实证汇总与论文裁决器离线验收

**演练结论：SYNTHETIC_REHEARSAL，不是发表绿灯。** 四份输入均为合成数据。即使模拟档位为 FULL_MAIN_CLAIMS，也不能把示例数值写成现实平台发现。本文是实现侧自测记录，不替代独立审查、正式采样或负责人批准。

## 1. 工作范围与封存

工作分支 exp/winter100-dev。只在 sandbox/prereg_winter_test_v1/paper_verdict_kit 新增文件；不提交、不推送、不切换分支。父目录原有 28 套工具包保持只读，不调用三柱工具写入或读取任何独立测试材料。没有读取密钥、安装依赖、接入模型或更改活动配置。

建包前以 sandbox 为相对根，逐文件计算 SHA-256。保护组覆盖 dryrun、runs、materials/dev、materials/dev_winter、materials/dev_winter_v2 及父目录的 PREREGISTRATION_PROTOCOL.md；父目录组覆盖原有全部文件，排除本包。协议在两组重复计入，不将两组相加。baseline.json 固定 117270 字节，SHA-256 为 c06de3b12f4032bc482c1eff0c23cd6218f2d1069dacbd38ce65355ef03184e1。验收先核对清单身份，再独立重扫两次。

| 比较（新增、删除、变更） | 保护 620 | 父目录 336 |
|---|---|---|
| 开发前 → 验收前 | [0, 0, 0] | [0, 0, 0] |
| 验收前 → 验收后 | [0, 0, 0] | [0, 0, 0] |
| 开发前 → 验收后 | [0, 0, 0] | [0, 0, 0] |

## 2. 输入与裁决口径

四个 UTF-8 JSON 对象的完整字段见 example/inputs。mode 只能是 REAL 或 SYNTHETIC。blind_qa.fields 为非空“核心字段名 → {kappa, alpha}”映射；所有提供的字段都参与检查，核心字段名单须由上游负责确认。计数为非负 JSON 整数，不接收布尔值。方案与分层是无重复非空字符串列表，允许空列表。分数使用整数字符串、普通十进制字符串或正分母分数字符串，按 Fraction 比较，拒绝 JSON 浮点数、科学计数法、零分母、重复键及缺失或多余字段。κ、α 限于 [-1,1]，比例 [0,1]，降幅 [0,100] 个百分点。只审核汇总契约，不从原始样本重算 Holm 检验、帕累托关系或盲标一致性。

- 真实性与质控分开判定。任一合成输入使 release_verdict 锁定 SYNTHETIC_REHEARSAL，simulated_tier 保留假若全真时的档位；全真时水印 REAL，正式档位由 release_verdict 给出。模式是输入声明，不是来源认证。
- 双盲必须 PASS 且每一核心字段 κ、α 均 ≥ 4/5。799/1000 熔断，4/5 放行。失败时 tier 为 HOLD_PAUSE，即使三柱都支持也暂停确认性解读，按协议全样本重盲标并披露偏差。合成且熔断时模拟档同样暂停。
- 每柱两个条件，满足 2、1、0 项依次为 SUPPORTED、PARTIAL、NOT_SUPPORTED。C1：错配率 ≥ 1/10 且平台显著对 ≥ 1。C2：存在 L 底线通过方案，且（存在 H/L 悬崖或 W2 被严格支配）。本版仅将明确指定的 W2 视为高分加权方案，其他方案被支配不自动计入；两条件不要求同一方案。C3：显著退化对 ≥ 1 且包装主导层 ≥ 1。幽灵率、H 显著对、前沿、最大降幅等原样披露，不附加未经指定的阈值。
- 质控通过后，全支持为 FULL_MAIN_CLAIMS，全不支持为 NEGATIVE_BOUNDARY_PAPER，其他为 BOUNDARY_DOWNGRADE。**待负责人确认**：原需求未覆盖零柱完全支持但有 PARTIAL 的组合，保守归入降档而不宣称全否定。weaken 逐项列出非完全支持柱。允许与禁止清单优先服从真实性和质控锁。

A/B/C/D 分级体系源自行业团标 T/CAPT 026—2026，非本团队自创。此为指定归属声明。引用不等于采纳，代理评级与页面判定错配不等于防御失效，商业内容不证明恶意投毒。上游仍须报告 U 类上下界、区分题与页面分析单位；本工具不补造缺失证据。

## 3. 示例读数与产物

| 柱 | 合成触发值 | 模拟结果 |
|---|---|---|
| C1 | 400 条引用，错配率恰为 1/10，Holm 显著平台对 2 | SUPPORTED |
| C2 | W1、P1 通过底线，W3 触发悬崖，W2 被支配 | SUPPORTED |
| C3 | 显著退化对 2，最大下降 25/2 个百分点，H-commercial 为包装主导层 | SUPPORTED |

双盲样本 80，两个字段最低 κ 和 α 均为 4/5。上述三行仅用于检查分叉。example/out 内的 verdict_summary.json 包含原始四路摘要、布尔条件、证据、定档和清单；verdict_tables.md 面向汇报；verdict_tables.tex 是 booktabs 表片段，需中文排版环境，已验证十种特殊字符转义，未调用外部 TeX 编译器。verdict_report.html 使用内联打印样式、无脚本、无外链，CSP 为 default-src 'none'; style-src 'unsafe-inline'。verdict_manifest.json 记录四件文件的原始字节数与 SHA-256；去掉 self_sha256 后，键排序、无额外空白、非 ASCII 不转义、UTF-8 编码计算自哈希。

验真从内嵌输入重新裁决并逐字节核对五件文件，不信任清单给出的任意路径。哈希不是数字签名，不能鉴别整套一致替换。假设本地单写者、运行中无并发替换；五件写入不提供跨文件原子事务。若中断导致残缺，先人工保全现场，不用强制覆盖绕过检查。

## 4. 复现与回滚

在本包目录使用 Windows CPython 3.12.14，标准库，所有命令均带 -B -X utf8。PowerShell 示例：

```powershell
$inputs = @('--blind-qa','example/inputs/blind_qa.json','--mismatch','example/inputs/mismatch.json','--defense','example/inputs/defense.json','--shortcut','example/inputs/shortcut.json')
python -B -X utf8 paper_verdict.py evaluate @inputs
python -B -X utf8 paper_verdict.py verify
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 paper_verdict.py build @inputs
python -B -X utf8 paper_verdict.py build @inputs --force
python -B -X utf8 test_paper_verdict.py
python -B -X utf8 parent_check.py
python -B -X utf8 acceptance.py
```

默认输出 example/out，build、verify 和 rollback 可显式指定 --out。读写位置限包内；拒绝 ..、链接、重解析点和非单链接普通文件。重复构建返回 2，仅完整验真的旧套件接受 --force。回滚先验全套，再按固定五个文件名逐件核对删除；任一处手改则整套拒绝，额外文件不参与删除。回滚不删除源代码或空输出目录。验收重跑只替换完全匹配当前合成夹具的示例，遇到其他内容停止。

## 5. 验收证据与环境限制

- 初次单测 71 项有 3 项错误，退出 1。两项是重解析模拟对象缺少 st_mode，已补齐；另一项是受限环境拒绝创建真实硬链接（WinError 5）。经授权在同一包内复跑，真实硬链接创建、拒绝读取及清理均成功。真实符号链接仍遇 WinError 1314，未取得创建权限；采用 Path.is_symlink 和文件、目录 FILE_ATTRIBUTE_REPARSE_POINT 三项受控模拟，不声称真实符号链接创建成功。
- 最终单测 71/71，跳过 0。含 12 个逐柱条件组合、混合模式、双锁、精确边界、非法输入、输出转义、清单自哈希、篡改及额外文件保留。示例普通重建被拒，合法强制构建通过；分别改动 Markdown、清单后，验真、强制构建、回滚均返回 2。预演不改字节，真实回滚后重建 5/5 哈希一致。临时目录内另验证 note.txt、other.bin 原样保留。
- 父回归 33/33，跳过 0。runpy 运行未改动的 verify_p1.py，覆盖 tempfile.tempdir 与 TemporaryDirectory（包括显式 dir），退出恢复目录、导入路径、测试运行器及临时配置。包内临时目录和缓存残留 0。
- sys.addaudithook 拦截 socket.*、urllib.Request、http.client.connect、http.client.send 及越界文件写入。离线单测以独立计数器直接注入五个事件名，不发起网络操作。运行计数 socket_events=0、api_calls=0、费用 ¥0.00。父套件输出的预占金额与计划请求数只是离线预算测试。审计钩子是本程序的运行约束，不替代操作系统安全隔离。
- development.json 保存前期命令、合并输出与退出码，包括首次失败及重试；一次只读检查输出被工具截短，不作为验收依据。paper_verdict_verification.log 保存本次完整验收合并输出、退出码、三阶段对比、逐件 SHA-256 与字节数、首行回读和新增源码差异。以日志末尾 acceptance exit=0 和 END OF RECORD 为验收生效条件。

**结论：仅通过离线工程自测，未形成确认性论文结论。**

# 寒假离线总检与合成穿行验收

结论：九套既有测试 126/126、新增测试 14/14，失败 0、跳过 0；16 段穿行全部退出 0。仅验证离线工程衔接，不构成正式研究结果或独立放行。

## 分支、边界与指纹
- exp/winter100-dev。写前工作区已有未跟踪项，未清理、未切换分支、未提交或推送。永久新增文件仅在 sandbox/prereg_winter_test_v1/winter_rehearsal_kit/。
- 写前 PowerShell SHA-256 快照与验收后 Python 逐项比对：开发池 10 + 101 + 100，dryrun 385，runs 23，协议 1，共 620；父目录原有文件 85（含协议，去重共 704）。新增、删除、内容改变均 0。baseline.json 以 sandbox 为相对根；未访问独立测试集。
- 实际另有 suite_health_kit，计入原文件指纹，不把其总检递归加入指定九套。健康检查在临时副本运行原脚本，按白名单发现 test_*.py；既有根测试会核对开发池。合成演练不读取这些池，仅复制代码、空模板和配置模板，自建 210+96 条虚拟参照记录。
- 本工具只导入标准库及同目录模块。既有协作与引用入口本身导入环境预装的 openpyxl，即使走 CSV 也需要该环境；未安装任何包。Python 3.12.14，PYTHONHASHSEED=0，固定合成输入。
- 主进程及各 Python 子命令先注册 sys.addaudithook，socket.* 计数并阻断。实测 socket 0；只走 dry-run 和既有离线测试，真实 API 0、费用 ¥0.00（按执行路径，不是账单查询）。

## 既有测试
入口 | 通过 | 退出码 | socket
---|---:|---:|---:
verify_p1.py | 33 | 0 | 0
platform_citations_kit/test_citations_kit.py | 9 | 0 | 0
paper_tables_kit/test_paper_tables.py | 8 | 0 | 0
authoring_qa_kit/test_authoring_qa.py | 10 | 0 | 0
winter_collab_kit/test_winter_collab.py | 14 | 0 | 0
model_adapter_kit/test_model_adapter.py | 16 | 0 | 0
snapshot_archive_kit/test_snapshot_archive.py | 13 | 0 | 0
release_package_kit/test_release_package.py | 12 | 0 | 0
blind_hint_kit/test_blind_hint.py | 11 | 0 | 0

## 新增测试

- test_e2e：通过；16 段、编码与仲裁字段
- test_force：通过；存在返回 2、强制写入
- test_generate_and_tamper：通过；生成清单、改协议哈希返回 1
- test_health：通过；九套总检及双报告
- test_invalid：通过；非法清单返回 2
- test_offline_hook：通过；模拟事件拦截计数，不发网络事件
- test_pair_collision：通过；双报告任一冲突均拒写
- test_parent_inventory：通过；增删文件差集
- test_pinned_snapshot：通过；固定基线逐项相同
- test_protected_only：通过；兼容 620 条清单
- test_reparse：通过；链接风险
- test_rollback：通过；预演、清理、逐文件还原
- test_rollback_unknown：通过；拒删非归属文件
- test_traversal：通过；路径穿越和父目录写保护

Windows 创建真实符号链接返回 WinError 1314；受控模拟 lstat 重解析点验证通过，未将模拟记为真实建链。

## 全链路合成穿行
CSV 逐件验证 UTF-8-SIG，JSON、JSONL、Markdown、LaTeX 验证 UTF-8。原始命令、表头、行数、字节数、指纹和退出码见 e2e_summary.json。

步骤 | 退出 | 字段及结果
---|---:|---
题本质检 | 0 | 100 题、32 列；检查 summary 而非仅看退出码
五人拆表 | 0 | id/domain/normal/H/L；5×20
五人合表 | 0 | 32 列全值回比
快照回填 | 0 | id → b_review 五段
指纹双签 | 0 | 100/100
题本转换 | 0 | pub_A…D → publishers；p0…5 → pages
双模型模拟 | 0 | model/parent/group/variant/stage/key
模拟盲裁计分 | 0 | 节点 JSON 数组 → 9600 个 key 标签 → stats.descriptive
引用转换 | 0 | citation_id/platform/original_grade/page_evidence 等 11 列
四平台抽样 | 0 | 2160 → 270；blind_id 与私有映射
非诱导线索 | 0 | blind_id/page_evidence → access
仲裁前信度 | 0 | content_grade/citation_exists/visible_adoption；锁定原评
分歧清单 | 0 | blind_id/differences/A_content_grade/B_content_grade
模拟第三人裁定与上下界 | 0 | 1 条分歧取 B，回填 270 条全表 → stdout JSON
论文五表 | 0 | stats + lock.result + bounds → Markdown/LaTeX
严格发布安检 | 0 | 仅扫描两份论文表；files/red/yellow

初演统一答案触发 100 题重复黄标。改为逐题不同的合成答案，未调整 QA 阈值；最终 100 通过、0 需复核、0 返工。两模型共 19,200 节点；仲裁前信度 PASS，1 条分歧模拟取 B，270 条全表计算 U 界；五表两种格式，严格安检 2 文件，红黄均 0。

## 接口契约核查发现
- QA 退出 0 表示报告生成，另验 summary.必须返工；快照阶段重算 b_review 首段。
- 节点是 JSON 数组，不是引用帧；score 另需 key→标签。四平台引用是独立合成支路，不把模型节点冒充引用。
- diff-arb 仅输出分歧，bounds 要完整裁定表；bounds 输出在 stdout，转存 UTF-8 JSON 供 --blind-bounds。
- CSV 写出带 BOM，按 utf-8-sig 读入；节点及引用文件不带 BOM。未发现必须修改上游代码才能贯通的差异。

## 复现和回退
在本目录运行（已有输出时仅有意替换才加 --force）：

~~~text
python -B -X utf8 rehearsal_cli.py verify-protected
python -B -X utf8 rehearsal_cli.py verify-protected --generate local_snapshot.json
python -B -X utf8 rehearsal_cli.py verify-protected --baseline local_snapshot.json
python -B -X utf8 rehearsal_cli.py health-check --output-dir . --force
python -B -X utf8 rehearsal_cli.py e2e-rehearsal --output-dir . --force
python -B -X utf8 test_winter_rehearsal.py
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
~~~

真实目录仅预演。独立临时副本放入四份真实汇总，预演不变，实清仅删四份带归属标记的汇总；父目录哨兵、四份源码与基线 SHA-256 全部逐字节还原，临时目录已移除。回退不递归，不删自定义目录、源码、证据或清单。

## 新增文件（相对本目录）
文件 | UTF-8 字节 | SHA-256
---|---:|---
baseline.json | 82628 | 366fb7f7ff1b32b607b8037b40c69617be9a20ff259756fdec4d32d1ab3da94a
e2e_summary.json | 35764 | 3560205f74e3d0bf31563520472ca769d97d6f37d8e85bf745295ccd1ece2d9d
e2e_summary.md | 12751 | d58bf47e5727fee1c62c0db0067bdcbbcba14d2e39a3535ecca649a5f284e539
health_summary.json | 35036 | 725e4fd089f65f862cad8a20c2eab323ee7dd7fd86ef14c559664e2852e3bf2b
health_summary.md | 2778 | f3219fb95e7a0af4e2196bbd413644090376477f51c30a0964bdc914ef53c527
rehearsal_cli.py | 9923 | a1846cfb9659266505e297b4adf6280ca28650e72281778786b7c1feb304784c
rollback.py | 1777 | dccc4c44e8c004d644bf0832711a55f2a835fc71f6c52838394ea6a785f37cec
synthetic.py | 9938 | 3164487157baa2520cad795f593b64a429495e10f9c36e7a43b1486c577f30ea
test_winter_rehearsal.py | 7062 | a291780543a1db15a8d4e85aa99bff4ce18d76c6bcc098ac7213c4e977bb8d99

另有 REPORT_FOR_GEMINI_WINTER_REHEARSAL.md（本报告）、winter_rehearsal_verification.log（验收日志）。为避免自引用，二者最终字节数及 SHA-256 与上述文件一并列于独立封签 SHA256SUMS.txt，封签不自签。

验收记录结束。

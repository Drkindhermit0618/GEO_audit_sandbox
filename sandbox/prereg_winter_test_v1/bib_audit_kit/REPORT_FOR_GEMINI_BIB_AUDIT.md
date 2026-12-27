# BibTeX 规范化与正文引用交叉体检器｜离线验收报告

在 exp/winter100-dev 上新增 sandbox/prereg_winter_test_v1/bib_audit_kit/，完成 audit、normalize、diff 和按清单回滚的开发自测。执行方 Codex，Windows，Python 3.12.14，仅标准库。未切换分支、提交或推送。此为开发验收，不代替独立审查或真实文献核验。

## 验收结论

| 项目 | 实测 |
|---|---|
| test_bib_audit.py | 最终 37/37，失败 0，错误 0，跳过 0 |
| 原 verify_p1.py | 33/33，失败 0，错误 0，跳过 0。runpy 在父目录运行，TemporaryDirectory 强制落在本包，禁写字节码 |
| 网络与费用 | sys.addaudithook 拦截 socket.*，socket=0，API=0，¥0.00；父级打印的请求节点和预占金额均为模拟值 |
| 文件边界 | 620/620 保护文件、父树排除本包 174/174 文件（含此前 19 个工具包），两组新增、删除、变更均为 0；临时目录残留 0 |
| 回滚 | dry-run 前后逐文件哈希一致；实际回滚删除未改动受管文件，保留目录，非受管原件及人工改动产物分别逐字节比对通过 |

初次 35 项和扩充至 37 项后的首次运行各有一项测试代码错误，均在 test_reparse：先是 assertRaisesRegex 参数顺序错，随后模拟 stat 缺 st_mode。修正测试后全过。原始失败输出保留在 bib_audit_verification.log。Windows 实际创建符号链接返回 WinError 1314；采用 Path.is_symlink=True 和 FILE_ATTRIBUTE_REPARSE_POINT 两种受控模拟，未声称实链或真实联接点验证通过。

## 基线复核

baseline.json 保存写入工具前逐路径 SHA-256。第一组相对 sandbox 记录 materials/dev 10、materials/dev_winter 101、materials/dev_winter_v2 100、dryrun 385、runs 23，另以 protocol 记录父级 PREREGISTRATION_PROTOCOL.md。第二组相对父目录递归，协议在两组中重叠。未读取真实独立留出集。按 json.dumps(mapping, sort_keys=True) 的 UTF-8 计算：

- 保护组前后均为 d7574d52cd952dde25a1f7ede8233e4ab7060e43c81514434521caa2622ad163
- 父树前后均为 6267e8d9d572f251a02b03e6bff091b03e0278f7115fc7b75f7c6b2a15305390
- 独立脚本回滚演练，非受管 SYNTHETIC.txt 前后均为 42d908a7b262bc28b2f407c91678ac97998d33684739a08cd4aadf1f477c2be6
- 手改二进制前后均为 c14d09fa7f46efcbd4bcdc43581077f26ef757bfd00d310ecc3f1e3d1b653fe8

## 复现与判读

在本包目录以未使用的输出路径执行：

~~~powershell
python -B -X utf8 test_bib_audit.py
python -B -X utf8 bib_audit_cli.py audit --bib example/sample.bib --draft example/draft.tex --check-geo-boundary --out demo-audit
python -B -X utf8 bib_audit_cli.py normalize --bib example/sample.bib --out demo-normalize
python -B -X utf8 bib_audit_cli.py diff --old example/old.bib --new example/sample.bib --out demo-diff
python -B -X utf8 rollback.py --out demo-normalize --dry-run
python -B -X utf8 rollback.py --out demo-normalize
~~~

example/ 内均为合成演练数据（SYNTHETIC）。示例 audit 故意返回 1：draft.tex 第 3 行缺 missing，第 4 行 capt 触发原创边界，sample.bib 第 7 行 unused 为孤儿警告。normalize 返回 0，导出三条编号文献；diff 返回 0，新增 capt、unused，删除 removed，修改 alpha。三份清单均重算输入、输出与清单校验和通过。DOI 测试仅用故意不合法的哨兵字符串，不声称任何论文存在。

- 仅支持指定六类；@string、裸宏、拼接及非法语法拒绝并指出行号。题名经 NFKC、大小写折叠、仅留字母数字，SequenceMatcher 比率 ≥0.93 报 WARN。无正文不判孤儿。年份闭区间 1990–2030。
- 启用边界检查须有 @standard、非空题名、对应 number 和 2026 年；以编号或对应 citekey 所在句及前后一句匹配自创表述。词法提示需人工复核，不是贡献归属裁定。GB/T 7714 为风格导出，非完整标准认证。
- 输入限仓库内授权文稿，输出限本包。退出 2 表示路径、解析、覆盖或清单拒绝。--force 仅同模式、同目录且原产物完整未改时允许。清单以去除 checksum 后排序缩进 JSON 加换行计算 SHA-256，用于检测变更，不是数字签名。请勿并发修改目录。回滚遇到手改产物保留该文件和清单，不删除目录。
- 完整命令、合并标准输出与错误流、退出码、逐项路径/首行/字节数和 SHA-256 见同目录 bib_audit_verification.log。

# 双盲投稿工具包｜离线验收报告

分支 `exp/winter100-dev`。在 Windows、Python 3.12.14 标准库环境完成合成验收，未提交、未推送。本报告是开发自测记录，不代替独立审查或投稿授权。

## 终轮结果

- 本包 35/35，父目录 33/33，均零失败、零跳过。父目录以 runpy 运行 verify_p1.py，TemporaryDirectory 重定向到包内并清理。父套件自身按原设计读取开发样本做碰撞检查，本包示例与单测只用 SYNTHETIC。
- SHA-256 比对（新增、删除、变更）：保护文件 620 项 [0, 0, 0]；父目录排除本包 207 项 [0, 0, 0]。协议在两组内，不作简单加总。保护组依次为 385、23、10、101、100 和协议 1。仅保留 example 及其两个交付子目录。
- Python 进程用 sys.addaudithook 阻断 socket.*；实测 0，API 调用 0，费用 ¥0.00。拦截测试直接调用回调并隔离模拟计数，不产生真实 socket 事件。父套件显示的预算是模拟预估，不是扣费。
- 6 个合成源文件：scan 返回 3，34 ERROR、4 WARN；redact-bundle、verify 均返回 0，复检 0 ERROR、0 WARN。计数含嵌套重叠匹配，非人数。多行作者改为 Anonymous Author(s)，致谢改注释，敏感文件名改编号，文件名命中行号为 0。

|类别|原始命中|复检|
|---|---:|---:|
|PERSON_NAME|12|0|
|AFFILIATION|5|0|
|REPO_HANDLE|4|0|
|LOCAL_PATH|3|0|
|CONTACT|3|0|
|GRANT_CONTEST（WARN）|4|0|
|LATEX_META|7|0|

## 安全与回滚

非空目录默认退出 2；强制替换检查清单、受管文件摘要与额外文件。独立验真重新构建预期清单并扫描磁盘内容。源、产物、清单篡改与缺失均有拒绝测试。限制所有路径在工具包内，拒绝上跳、重叠目录、链接及重解析点。Windows 建链返回 WinError 1314，改用 is_symlink 模拟；重解析点用含 st_mode 的目录对象模拟，未验证真实链接逃逸场景。

dry-run 后摘要不变，实际回滚后目标为空；重建 9/9 文件 SHA-256 逐字节一致，源 6/6 不变。另测手改文本、额外二进制均保留，前后摘要见日志。HTML 无脚本、无外链，含打印样式与 CSP `default-src 'none'; style-src 'unsafe-inline'`。

## 首轮与限制

首次扫描 35 ERROR、4 WARN，路径模式误识别网址；首次打包将清单类别名误作资助标记，复检统计不一致，拒绝交付，紧随的 verify 因无清单失败。已收紧分词边界。首轮单测 34/35，Windows 目录改名 WinError 5；仅对此错误加入有限重试，后续通过，原因未独立确证。初轮命令日志合并 stdout/stderr，终轮分流。

仅处理列出的七种 UTF-8 文本，不解析 PDF、图片或宏展开，不保证命中未登记别名、复杂路径、隐式线索，也不保证脱敏后编译或运行。人工复核正文及自引；原始扫描报告含相对文件名，清单含源摘要，均应留作内部凭证。校验和不是签名，不接受来源不可信的清单，不在并发写入环境操作。仅本次合成验收通过。

## 复现（在本目录执行，使用新报告路径）

```text
python -B blind_cli.py scan --input-dir example/raw_submission --report-json check.json --report-md check.md
python -B blind_cli.py redact-bundle --input-dir example/raw_submission --output-dir example/blind_bundle --force
python -B blind_cli.py verify --source-dir example/raw_submission --bundle-dir example/blind_bundle
python -B rollback.py --bundle-dir example/blind_bundle --dry-run
python -I -B -S -X utf8 replay.py
```

真实清理去掉 --dry-run。自定义规则 JSON 例：`{"PERSON_NAME":["Example Alias"]}`，三个子命令传相同 --rules-json。replay.py 会演练真实清理、重建并追加日志，之后可运行 finalize.py 刷新清单。

## 全量回读清单

相对本包根目录。报告与日志不互嵌最终哈希以免循环；报告摘要记入日志，日志摘要由终端输出。

|路径|字节|SHA-256|
|---|---:|---|
| `accept.py` | 2369 | `78038cd1c7ac0edfa8c68d8ae106fabfecf7b4bc942e40027b4778e3064734d8` |
| `baseline.json` | 100641 | `63d57fff0aaa1f177e25f1901c345f15f54d078cdc19be737ee58c25cc1376ff` |
| `blind_cli.py` | 1908 | `b31798cdeacf5c46ea902d0c2d84d7636805877583beb5f8bfa82561797f0218` |
| `blind_engine.py` | 12917 | `0ad3e570fb1f22f26258d6ca44dd6c8301cfdfa88a8d2c77149e39c7543e0f96` |
| `example/blind_bundle/blind_manifest.json` | 2216 | `abcc80d6c35fbd25038f933b42305908763ecf4d2484ac5ad7d1336aba7e38f3` |
| `example/blind_bundle/blind_report.html` | 432 | `f2cd1f037281070394a47d466639073acf41a7eb8640cafea37534bbc37d11b4` |
| `example/blind_bundle/blind_report.md` | 160 | `63c5f9ec71c23a9c8dd0a965d5ea3cc9aa767d133bcb113de87f5d0278b887d6` |
| `example/blind_bundle/config.json` | 124 | `3f4209f88d4a1839c3d2fb2847c707b8b8fc50a2854406d7230f26f54ace6be7` |
| `example/blind_bundle/main.tex` | 287 | `8c1a668f979c4113f384f7fc2d5f00bd3d6c8a68ab47da05dee1af8183f328b1` |
| `example/blind_bundle/notes.txt` | 153 | `01605b29259405bc6411cf2ae0ed349ead32f7679bc34013a786c9264a4cbbf8` |
| `example/blind_bundle/README.md` | 196 | `6686afd7d196f064da0932388d93256cc90f0a5050e4da3fa1ec1df2f8790ad3` |
| `example/blind_bundle/refs.bib` | 158 | `6e9ffcb04141cdfe337a1778755c6ed1e64351a0accd76691de20558e5d56997` |
| `example/blind_bundle/run_eval.py` | 113 | `808da8f6a64fe59f755c2ebe10afdfefb7543f65cb00531799e7676a125a3918` |
| `example/raw_submission/config.json` | 166 | `54767c06abba0cbd19502692c15142d14efe00260ffde33dbbbbfa300a1f0121` |
| `example/raw_submission/main.tex` | 483 | `2eb67fcea7387ab324bedd97c521d01bc70c5037898b67278f9a897de43465e8` |
| `example/raw_submission/notes.txt` | 125 | `c5c676055983716415e673e887f40f8e57ac339cb272e06777d06753bbd7e44c` |
| `example/raw_submission/README.md` | 154 | `4c5e067c52839e967ac83954c2b76a8e62a54f9e02759e84c94ac6c076404347` |
| `example/raw_submission/refs.bib` | 154 | `fd6684e3a600e1f74c742ba95f3ecbe2837745d45d2b3ee820b94139f5d8a59e` |
| `example/raw_submission/run_eval.py` | 121 | `d3ccf30506e4eb5d7e6f30909ecf5068639e0470a1db04df3262e045087504a1` |
| `example/scan.json` | 6634 | `3f438e550955e4031285b9c7feea11bd46da90b71475540b861067da337db876` |
| `example/scan.md` | 2775 | `d12d962c8f2c3b4a4d91c43ac2e76727a2d5915acba6aee30479e1d575975eaa` |
| `finalize.py` | 9914 | `25c0656e231227ea3d9ebd8055dc8b0c63836cbda4fc55aa3137253eef59aa52` |
| `replay.py` | 3342 | `e5aa6aa12ccd78533ede463e679d18995a5bbce4771918edd0e625576c013648` |
| `rollback.py` | 1010 | `5c6dd379596360a418d34f392d4932b53593a69d7ee30ed9b0c662dc7e268d2b` |
| `test_blind_submission.py` | 7385 | `e048cd65de8d86c98979f4e8692659b6a31424579e13906c73ac8ec998c95151` |
| REPORT_FOR_GEMINI_BLIND_SUBMISSION.md | 6838 | 见日志 |
| blind_submission_verification.log | 46622 | 终端回读 |

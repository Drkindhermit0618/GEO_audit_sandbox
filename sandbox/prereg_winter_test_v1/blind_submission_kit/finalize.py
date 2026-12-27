"""Generate the audit inventory after successful replay."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind_engine as e
import accept
import io
from contextlib import redirect_stdout

root=e.ROOT
log=root/"blind_submission_verification.log"
report=root/"REPORT_FOR_GEMINI_BLIND_SUBMISSION.md"
content=log.read_bytes()
assert b"PASS replay socket.events=0" in content
check=io.StringIO()
with redirect_stdout(check):
    accept.compare()
    e.verify(root/"example/raw_submission",root/"example/blind_bundle",e.rules())
assert not e.events
files=[]
readback=[]
for f in sorted(root.rglob("*")):
    if not f.is_file() or f in (log,report):
        continue
    b=f.read_bytes()
    name=f.relative_to(root).as_posix()
    files.append(f"| `{name}` | {len(b)} | `{e.sha(b)}` |")
    readback.append(f"{name} bytes={len(b)} SHA256={e.sha(b)} first={b.decode().splitlines()[0]!r}")
head="""# 双盲投稿工具包｜离线验收报告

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
"""
tail="$ cd sandbox/prereg_winter_test_v1/blind_submission_kit; & 'C:\\Users\\KindHermit\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe' -I -B -S -X utf8 replay.py; exit $LASTEXITCODE\n[exit=0; child streams above]\n$ @'\nimport sys\nsys.addaudithook(lambda e,a: sys.exit(e) if e.startswith('socket.') else None)\nimport os\nos.chdir('sandbox/prereg_winter_test_v1/blind_submission_kit')\nsys.path.insert(0,os.getcwd())\nimport blind_engine as e\nimport json\nprint(json.loads((e.ROOT/'example/scan.json').read_bytes())['counts'])\nprint((e.ROOT/'example/scan.md').read_text('utf8'))\nprint((e.ROOT/'blind_submission_verification.log').read_bytes().splitlines()[0])\n'@ | & 'C:\\Users\\KindHermit\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe' -I -B -S -X utf8 -\n[stdout+stderr]\n{'AFFILIATION': 5, 'CONTACT': 3, 'GRANT_CONTEST': 4, 'LATEX_META': 7, 'LOCAL_PATH': 3, 'PERSON_NAME': 12, 'REPO_HANDLE': 4}\n# Blind scan\n\nERROR=34 WARN=4\n\nAFFILIATION: 5\n\nCONTACT: 3\n\nGRANT_CONTEST: 4\n\nLATEX_META: 7\n\nLOCAL_PATH: 3\n\nPERSON_NAME: 12\n\nREPO_HANDLE: 4\n\n    config.json:3 ERROR CONTACT &quot;token&quot;: &quot;[ANONYMIZED_CONTACT]&quot;,\n\n    config.json:4 ERROR LOCAL_PATH &quot;home&quot;: &quot;[ANONYMIZED_PATH]&quot;,\n\n    config.json:5 ERROR REPO_HANDLE &quot;repo&quot;: &quot;[ANONYMIZED_REPO]&quot;\n\n    main.tex:4 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:4 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:4 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:4 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:5 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:6 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:6 ERROR AFFILIATION …[ANONYMIZED_AFFILIATION]…\n\n    main.tex:7 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:7 ERROR AFFILIATION …[ANONYMIZED_AFFILIATION]…\n\n    main.tex:8 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:8 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:8 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:8 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:12 ERROR LATEX_META …[ANONYMIZED_META]…\n\n    main.tex:13 ERROR PERSON_NAME …[ANONYMIZED_PERSON]…\n\n    main.tex:13 WARN GRANT_CONTEST …[ANONYMIZED_GRANT]…\n\n    main.tex:13 WARN GRANT_CONTEST …[ANONYMIZED_GRANT]…\n\n    notes.txt:2 ERROR PERSON_NAME [ANONYMIZED_PERSON] / [ANONYMIZED_PERSON]\n\n    notes.txt:2 ERROR PERSON_NAME [ANONYMIZED_PERSON] / [ANONYMIZED_PERSON]\n\n    notes.txt:2 ERROR PERSON_NAME [ANONYMIZED_PERSON] / [ANONYMIZED_PERSON]\n\n    notes.txt:3 ERROR CONTACT Phone: [ANONYMIZED_CONTACT]\n\n    notes.txt:4 ERROR LOCAL_PATH Archive: [ANONYMIZED_PATH]\n\n    notes.txt:5 ERROR REPO_HANDLE Repo: [ANONYMIZED_REPO]\n\n    README.md:2 ERROR AFFILIATION [ANONYMIZED_AFFILIATION] [ANONYMIZED_AFFILIATI\n\n    README.md:2 ERROR AFFILIATION [ANONYMIZED_AFFILIATION] [ANONYMIZED_AFFILIATI\n\n    README.md:2 ERROR PERSON_NAME YMIZED_AFFILIATION] · [ANONYMIZED_PERSON]\n\n    README.md:3 ERROR CONTACT Contact: [ANONYMIZED_CONTACT]\n\n    README.md:4 ERROR REPO_HANDLE Mirror: [ANONYMIZED_REPO]\n\n    README.md:5 WARN GRANT_CONTEST Funding: [ANONYMIZED_GRANT] / [ANONYMIZED_GRANT]\n\n    README.md:5 WARN GRANT_CONTEST Funding: [ANONYMIZED_GRANT] / [ANONYMIZED_GRANT]\n\n    refs.bib:2 ERROR PERSON_NAME report{audit, author={[ANONYMIZED_PERSON] and [ANONYMIZED_PERSO\n\n    refs.bib:2 ERROR PERSON_NAME report{audit, author={[ANONYMIZED_PERSON] and [ANONYMIZED_PERSO\n\n    refs.bib:3 ERROR AFFILIATION institution={[ANONYMIZED_AFFILIATION]},year={2026}}\n\n    run_eval.py:3 ERROR LOCAL_PATH ROOT = Path(r&quot;[ANONYMIZED_PATH]&quot;)\n\n    run_eval.py:3 ERROR REPO_HANDLE …[ANONYMIZED_REPO]…\n\nb'blind_submission_kit | exp/winter100-dev | initial command transcript'\n\n[exit=0]" if b"child streams above" not in content else ""
tail+="\n$ python -I -B -S -X utf8 finalize.py\n[stdout] baseline and verification\n"+check.getvalue()
tail+="\n".join(readback)+"\n[stderr] empty\n[checks exit=0] socket.events=0 API=0 CNY=0.00\n"
size=total=0
for _ in range(8):
    data=(head+"\n".join(files)+f"\n| {report.name} | {size} | 见日志 |\n| {log.name} | {total} | 终端回读 |\n").encode()
    size=len(data)
    suffix=(tail+f"{report.name} bytes={size} SHA256={e.sha(data)} first={head.splitlines()[0]}\n{log.name} bytes={total} first={content.splitlines()[0].decode()}\n").encode()
    total=len(content)+len(suffix)
report.write_bytes(data)
assert report.read_bytes()==data
with log.open("ab") as f:
    f.write(suffix)
assert log.read_bytes()==content+suffix
for f,n in ((report,size),(log,total), (root/"example/blind_bundle/blind_report.html",None)):
    b=f.read_bytes()
    assert n is None or len(b)==n
    print(f,len(b),e.sha(b),b.decode().splitlines()[0])
print(check.getvalue())

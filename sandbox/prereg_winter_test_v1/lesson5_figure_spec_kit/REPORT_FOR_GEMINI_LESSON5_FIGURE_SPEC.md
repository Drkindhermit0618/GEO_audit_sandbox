# 第 23 套｜第五课 C 路线：先填图注，再选图

EMPTY_FIGURE_SPEC_ONLY / SYNTHETIC_REHEARSAL

本包只校验论文空图设计，不展示观测值、曲线或实验结论。A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。趋势、地图及 AI 作图暂未纳入本包。

## 结论与范围

本地工程自验通过，不代替独立审查、正式数据核验或合入授权。分支 exp/winter100-dev，HEAD 47f1b019468aa916e3ba074f4d6d15c25c095cef。新增范围仅 sandbox/prereg_winter_test_v1/lesson5_figure_spec_kit/。未执行 Git 写操作。

- Fig 1：先定义已评级引用与代理 A/B 引用两种分母，再选构成堆叠柱和错配率点图。U 类单列并要求上下界。引用不等于采纳。
- Fig 2：锁定同题三策略配对，只设计本地虚构情境；不以总分代替成对变化。
- Fig 3：先定人工减自动的分差方向，再选小提琴或云雨图，防止中位数掩盖双峰。
- Fig 4：每点是一平台对一题的回答；按平台分面，分箱色深只表示计数，不作因果解释。
- figure_spec_auditor.audit(card) 返回违规项，validate(cards) 拒绝空集和重复图号。13 个字段均要求非空字符串。四类任务可用 + 组合。图型词表及结论措辞按规则匹配，不能替代对自由文本的人工语义复核。被放弃的图型可在放弃栏讨论。

## 验收证据

CPython 3.12.14 标准库，PYTHONHASHSEED=0，-B -X utf8。审计钩子遇 socket 事件即中断。socket_events=0，api_calls=0，实际费用 ¥0.00。父级日志的预算只是既有测试断言。未访问真实留出集，未使用绘图库。

|检查|结果|
|---|---|
|独立随机目录测试|本包 58/58，父级 verify_p1.py 33/33，均零跳过。父级复制顶层代码、测试夹具和所需开发输入，不在原目录发现测试。|
|生命周期|重复 build 为 2，合法 --force 为 0。逐件追加单字节后 verify、强制构建、回滚共 15 次均为 2，未改变篡改现场。|
|回滚|副本预演无变化，真实移除仅五个文件；重建 5/5 字节与 SHA-256 一致，note.txt、other.bin 不变。|
|链接|首轮沙箱 WinError 5 阻止创建硬链接；获准重跑后真实硬链接三入口均拒绝。符号链接 WinError 1314，改用受控 lstat 模拟；首次模拟缺 Windows 属性报错，修正测试后通过，未声称实链通过。|
|保护范围|以 p1_before.zip 的 protected.json 核对 620 项；父目录排除 lesson5_figure_spec_kit、lesson5_provenance_kit、lesson5_briefing_kit 后 392 项。初始、构建后、验收末两组差异均 [0, 0, 0]。父目录按相对路径排序的 SHA-256 字典摘要 252d2fb4b40e7ce4c66a48d7a8e68ee8212b7a04770ad8349dceeb3dbf7248b6。|

## 复验与回滚

在包目录执行（python 指向 CPython 3.12）。已交付 example/out，直接验证即可。真实回滚只在需要撤销时执行；若文件缺失或已改动，先人工检查，不强制覆盖。

~~~powershell
$env:PYTHONHASHSEED='0'
python -B -X utf8 cli.py verify
python -B -X utf8 cli.py build --force
python -B -X utf8 rollback.py --dry-run
python -B -X utf8 rollback.py
python -B -X utf8 cli.py build
~~~

manifest 对其余四件记录字节数与 SHA-256；自身摘要按删除 self_sha256 后排序、缩进两格、UTF-8 非 ASCII 不转义、末尾 LF 计算。verify 从内置卡片重新渲染并比较全部五件，不信任磁盘清单。TeX 为中文文档片段，HTML 禁止外部资源与脚本。完整命令、首轮失败、复验、文件首行与指纹见 lesson5_figure_spec_verification.log。无待定工程参数；真实符号链接验证仍受系统权限限制。

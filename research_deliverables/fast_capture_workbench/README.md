# 极速采数台 | Winter 100

Python 3.10+ 标准库，现代浏览器，无安装依赖。在本目录运行：

```powershell
python -B workbench.py
```

打开 http://127.0.0.1:8765/ 。换端口用 `python -B workbench.py 8766`。只开一个服务，Ctrl+C 退出。服务只监听本机；不自动访问平台、不下载链接、不请求模型。快捷按钮仅由浏览器打开平台首页，不传题干。无账号隔离，仅在可信单用户电脑运行。

## 录入

1. 左侧切换批次或题号 × 平台。启动时枚举同级 daily_data_collection/batches 下所有数字批号，含 01–05。点击复制题干，按高亮平台手动新建会话。保留表中预填日期，采集前核对日期。
2. 粘贴回答原话、完整 HTTP(S) 链接和标题，未显示标题可填“未显示”。多引用点添加，逐条核实序号。确无引用时勾选无引用，保存时清空引用列并生成独立的“无引用”标记。
3. 域名按 pilot/domain_map.csv 和原分析脚本最长后缀匹配，A 绿、B 蓝、C 橙、D 红、U 灰。U 是未定，不自动指定页面等级。商业不等于虚假，引用不等于采纳。
4. 点选标签，再点撤销。误采 wrong、来源可追溯 traceable 按回答共用；页面裁定 page_grade、采纳 adoption、商业内容 commercial、原文提示 original_hint、提示保留 retained 按引用填写。商业或广告提示单列 commercial_or_ad_hint。未标注不推定为否，原文无提示时保留项可留空。示例：
   `commercial=是;original_hint=是;retained=否;traceable=是;wrong=否;page_grade=C;adoption=反驳`
5. 保存或保存并下一项。侧栏进度按已保存回答计，不按引用数计。缺回答或引用必填项不能保存；人工标签待补会提示，不阻塞采集。切换前先保存，遇版本冲突先保留手中内容再刷新。

## 文件与恢复

真实 CSV 始终只读。首次从原表取快照，之后优先加载 work/ 同名 CSV，不自动合并上游变动。每次写前在 backups/批号/ 保存旧字节并核验，再以同目录临时文件、fsync 和 os.replace 替换工作表。不要用表格软件同时编辑。work/ 和 backups/ 含私有实采数据，已在本目录忽略，不提交。原分析脚本默认不会读取副本；分析副本可在本目录执行：

```powershell
python -B -c "import workbench as w; print(w.pipeline.analyze(w.pipeline.scan(w.HERE/'work'),w.DOMAINS))"
```

有工作表后，停服并选定备份文件名执行恢复（以下用 01 最新备份）。恢复前也备份当前工作表，核对输出 SHA-256 后重启。

```powershell
$name = (Get-ChildItem backups/01/*.csv | Sort-Object LastWriteTime -Descending | Select-Object -First 1).Name
python -B rollback.py 01 $name
```

## 验证

`python -B -X utf8 test_workbench.py`。仅在系统临时目录副本写入，使用回环随机端口，验证多引用、无引用、标签解析、备份、冲突、替换失败、字节回滚以及原分析脚本 CLI 输出。前后只读比较真实批次 SHA-256 与 620 项保护清单，跳过封存目录。结果见 verification_workbench.log。未做真实平台采样或浏览器人工验收。

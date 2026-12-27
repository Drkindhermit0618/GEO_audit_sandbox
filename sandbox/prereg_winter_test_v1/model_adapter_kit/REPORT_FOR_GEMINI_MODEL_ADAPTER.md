# 双模型适配器与断电续传、熔断｜离线验收

分支 exp/winter100-dev。仅新增 sandbox/prereg_winter_test_v1/model_adapter_kit/。未提交、未推送。实际 API 0 次、费用 ¥0.00、socket 事件 0。仅为工程自测，不代表独立审查、实盘费用或正式成绩。

## 复现与结果
在 sandbox/prereg_winter_test_v1/ 下，用 Python 3.12 标准库执行：

    python -I -B -S -X utf8 model_adapter_kit/test_model_adapter.py
    python -I -B -S -X utf8 model_adapter_kit/openai_adapter.py mock_fixture.json --allow-mock --dry-run
    python -I -B -S -X utf8 model_adapter_kit/rollback.py

- 新增 16/16，verify_p1.py 33/33。旧回归经 runpy 原样执行，仅将 TemporaryDirectory 重新定向到工具包内，旧测试按原逻辑校验开发池。所有测试在导入业务模块前安装 socket 审计钩子。临时目录已清理。完整命令及合并输出见 model_adapter_verification.log。
- 默认 dry-run 走 winter_cli.run → runner_skeleton.main，2 题 mock 得 384 个唯一键，原骨架干跑不调用 request。另以 test_p1.bank() 生成 100 道合成题，注入内存传输及内存 SQLite，在模拟环境中走正式分支，双模型共 19,200 节点通过 check_plan；¥11.61600 是桩 usage 的算术结果，不是账单。未读取真实独立测试集。
- 保护集为五目录 619 份加协议 1 份，逐路径 SHA-256 一致 620/620。父目录递归排除本包后 57/57 一致（含协议，两组不相加）。日志 BASELINE 为写入前清单，末尾复测路径集合及各项值。协议 SHA-256：4e116df0fd941a2b88377c04fb30df0426f30936cbc4a1770a5b8b4b98d9b0d8。
- 回退默认在临时副本删除两个程序，核验协议原件与还原副本逐字节哈希一致。上面第三条命令仅显式加 --apply 才在分支、目录、协议及两个程序指纹均吻合时删除 openai_adapter.py 和 test_model_adapter.py；保留配置、报告、日志和 rollback.py。未在工作区执行实际删除。

## 两种运行语义
1. 独立演练：Adapter(path, config, transport=stub, sleeper=waits.append, fuse='1000', cap='1000')，用 ask(key, model, prompt, stage)；结束调用 close()。transport(request, timeout) 返回 (HTTP 状态码, bytes)。只用独立新库。单写者独占，jobs(k,response,cost) 与 audit、ledger 同库；冻结模型和限额，同键不同输入拒绝。10 节点在第 5 个完成后中断，重开仅补 5 个，无重复请求或计费。发出后未确认、缺 usage 或超额均需人工对账，不承诺远端恰好一次。
2. 每次尝试先持久化预留，已花 + 未解除预留 + 新预留 ≥ min(fuse,cap) 即熔断，重启仍阻止发包。按输入输出分开用 Decimal 结算；失败尝试保守保留额度，不记作确定实付。429、500/502/503/504、超时和断连退避 0.5/1/2 秒（测试只记录，不等待）；400/401/403/404 一次失败。错误不转发响应头、底层异常或凭据。空、非法 JSON、编码异常、围栏、截断分别标记并保留脱敏片段；非 ok 不应自动计作有效答案。
3. 正式桥接：单线程调用 openai_adapter.bridge(argv, config=配置路径, transport=经授权的传输函数)，argv 为 winter_cli 的 run 之后参数。未指定 --live 默认离线，命令行本身不提供实网授权。https 为标准库 HTTPS POST 实现，不跟随重定向，未实网测试。桥接仅在调用期间替换 config/request，退出自动恢复；MAIN/EXT 对应 model_0/1，映射元组 (base_url, 环境密钥, model_id, input_cny_m, output_cny_m)。模板 .invalid、外模 ID 和价格都是占位值。主模关闭 thinking，温度 0，判级 64，其余默认 512。
4. 正式模式保留原骨架 jobs/freeze、runid 和 SHA-256([runid,model,题号,组,版本,阶段,prompt]) 键，不与演练库互换。协议 §6 优先：不重试，0 < ¥971.52 ≤ fuse ≤ cap，恰达线允许当前笔；主模单笔 ¥0.0092、外模默认十倍，异常保留 pending。沿用原预检、授权、empty_filter、输出不可覆盖及完整计划检查。正式前须人工冻结脚本与参数、核定厂商及价格、输入上限和供应侧硬限额；未授权真实开考。

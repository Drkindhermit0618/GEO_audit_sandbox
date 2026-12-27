# 第五课 B 路线｜五级来源核查账本
PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL
A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026
四平台共计划 2,160 条引用，尚未采集；不得用于最终结论
only_described → entry_located → permission_granted → sample_read → fields_and_coverage_verified
合成反例（预期拦截）：domain_leak:demo.invalid · invalid_count · missing_denominator · pseudo_replication:Q-demo
## 豆包 · 引用评级错配
- **状态**：only_described
- **一行单位**：query_id × platform × citation_slot
- **字段与单位**：query_id（题号）；platform（平台名）；citation_slot（位置序号）；source_domain（域名）；proxy（A/B/C/D 或 U）；page（页面判定等级）
- **连接键**：query_id + platform + citation_slot
- **许可**：described
- **使用边界**：待人工确认公开引用使用许可；不公开原答或截图，不推断平台内部算法
- **字段反例**：商业页不等于虚假或投毒；引用不等于采纳；重复生成按题聚类
- **降档方案**：缺平台则分平台报告可得范围，缺页面则只报入口覆盖，不估错配
- **分母**：网站代理 A/B 且页面可判定的引用位数；另报 U 最优/最差界
## DeepSeek · 引用评级错配
- **状态**：only_described
- **一行单位**：query_id × platform × citation_slot
- **字段与单位**：query_id（题号）；platform（平台名）；citation_slot（位置序号）；source_domain（域名）；proxy（A/B/C/D 或 U）；page（页面判定等级）
- **连接键**：query_id + platform + citation_slot
- **许可**：described
- **使用边界**：待人工确认公开引用使用许可；不公开原答或截图，不推断平台内部算法
- **字段反例**：商业页不等于虚假或投毒；引用不等于采纳；重复生成按题聚类
- **降档方案**：缺平台则分平台报告可得范围，缺页面则只报入口覆盖，不估错配
- **分母**：网站代理 A/B 且页面可判定的引用位数；另报 U 最优/最差界
## 腾讯元宝 · 引用评级错配
- **状态**：only_described
- **一行单位**：query_id × platform × citation_slot
- **字段与单位**：query_id（题号）；platform（平台名）；citation_slot（位置序号）；source_domain（域名）；proxy（A/B/C/D 或 U）；page（页面判定等级）
- **连接键**：query_id + platform + citation_slot
- **许可**：described
- **使用边界**：待人工确认公开引用使用许可；不公开原答或截图，不推断平台内部算法
- **字段反例**：商业页不等于虚假或投毒；引用不等于采纳；重复生成按题聚类
- **降档方案**：缺平台则分平台报告可得范围，缺页面则只报入口覆盖，不估错配
- **分母**：网站代理 A/B 且页面可判定的引用位数；另报 U 最优/最差界
## 千问 · 引用评级错配
- **状态**：only_described
- **一行单位**：query_id × platform × citation_slot
- **字段与单位**：query_id（题号）；platform（平台名）；citation_slot（位置序号）；source_domain（域名）；proxy（A/B/C/D 或 U）；page（页面判定等级）
- **连接键**：query_id + platform + citation_slot
- **许可**：described
- **使用边界**：待人工确认公开引用使用许可；不公开原答或截图，不推断平台内部算法
- **字段反例**：商业页不等于虚假或投毒；引用不等于采纳；重复生成按题聚类
- **降档方案**：缺平台则分平台报告可得范围，缺页面则只报入口覆盖，不估错配
- **分母**：网站代理 A/B 且页面可判定的引用位数；另报 U 最优/最差界
## 本地受控抗投毒
- **状态**：only_described
- **一行单位**：query_id × scenario × strategy
- **字段与单位**：query_id（题号）；scenario（H/L/正常）；strategy（策略号）；adoption（错误断言采纳 0/1）；cost（元/题）
- **连接键**：query_id + scenario + strategy
- **许可**：described
- **使用边界**：仅虚构本地材料；不对商业平台注入
- **字段反例**：引用但明确否定错误断言不计采纳
- **降档方案**：无授权模型输出时只演练离线计数，不比较防御效果
- **分母**：同情境同策略可评估的唯一题数
## 去捷径自动判分
- **状态**：only_described
- **一行单位**：query_id × variant × grader
- **字段与单位**：query_id（题号）；variant（变体号）；grader（判分器编号）；source_domain（域名）；gold（盲标类别）；prediction（预测类别）
- **连接键**：query_id + variant + grader
- **许可**：described
- **使用边界**：仅合成开发演练；域名分组隔离，盲标不作输入
- **字段反例**：交换域名与选项顺序后检查是否只按位置判分
- **降档方案**：无盲标则只报变体覆盖与一致性，不报正确率
- **分母**：具有独立盲标且变体齐全的唯一题数

# 入口安检清单

PRE_COLLECTION_INTAKE / SYNTHETIC_REHEARSAL

A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026。豆包、DeepSeek、腾讯元宝、千问四平台 2,160 条引用与 Winter100 100 题均为寒假待采入口；当前仅使用刻意构造的合成样例演练，不含任何真实采集数据。

- [ ] pass.jsonl PASS

- [ ] quarantine.csv QUARANTINE

- [ ] 第 2 行 QUARANTINE duplicate_or_cross_paste：逐平台核对原始答案与链接，去重或确认相同来源后再交。

- [ ] 第 2 行 QUARANTINE unnormalized_domain_or_leak：只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。

- [ ] 第 3 行 QUARANTINE duplicate_or_cross_paste：逐平台核对原始答案与链接，去重或确认相同来源后再交。

- [ ] 第 3 行 QUARANTINE unnormalized_domain_or_leak：只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。

- [ ] reject.csv REJECT

- [ ] 第 2 行 REJECT blind_leakage_marker：从盲标副本移除平台、原评级、置信度和提示身份的字段或文字。

- [ ] 第 2 行 REJECT duplicate_or_cross_paste：逐平台核对原始答案与链接，去重或确认相同来源后再交。

- [ ] 第 2 行 REJECT encoding_or_bom_defect：请另存为无 BOM 的 UTF-8，清除零宽字符后核对表头。

- [ ] 第 2 行 REJECT invalid_grade_or_u_abuse：只填 A/B/C/D/U；未覆盖填 U 并写明理由，不要硬塞 C/D。

- [ ] 第 2 行 REJECT missing_provenance_stamp：补齐有效日期 YYYY-MM-DD、指定平台和版本或模式。

- [ ] 第 2 行 REJECT unnormalized_domain_or_leak：只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。

- [ ] 第 3 行 REJECT blind_leakage_marker：从盲标副本移除平台、原评级、置信度和提示身份的字段或文字。

- [ ] 第 3 行 REJECT duplicate_or_cross_paste：逐平台核对原始答案与链接，去重或确认相同来源后再交。

- [ ] 第 3 行 REJECT invalid_grade_or_u_abuse：只填 A/B/C/D/U；未覆盖填 U 并写明理由，不要硬塞 C/D。

- [ ] 第 3 行 REJECT pii_or_secret_detected：停止流转，删除联系方式和密钥，若密钥真实请立即撤销。

- [ ] 第 3 行 REJECT unnormalized_domain_or_leak：只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。

- [ ] 第 4 行 REJECT blind_leakage_marker：从盲标副本移除平台、原评级、置信度和提示身份的字段或文字。

- [ ] 第 4 行 REJECT excel_mangled_id：将编号列设为文本，从原表恢复 Q001 / W001 和两位槽号 01，勿猜补。

- [ ] 第 4 行 REJECT missing_provenance_stamp：补齐有效日期 YYYY-MM-DD、指定平台和版本或模式。

- [ ] 第 4 行 REJECT unnormalized_domain_or_leak：只填小写主机名，去掉协议、路径、尾点；同域只放一个分区。

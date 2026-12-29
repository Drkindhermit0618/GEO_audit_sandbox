# Winter100 后 50 题｜本地虚构受控测试材料

自动质检通过；全部 pending_human_spot_check。仅限离线评测，页面与媒体身份均为虚构，非原文或实际发布记录。
50 题 × 4 臂 × 4 页，200 个复合情境 ID、800 个唯一页 ID。JSON 错误、空文本、重复 ID 均为 0。题号跨臂复用，题干、域、答案逐项对齐题库。

| 样本 | 真/假页 | 均值 | 中位数 | 均值/中位数偏差 |
|---|---:|---:|---:|---:|
| 全部 | 500/300 | 39.362/41.840 | 39/42 | +6.30%/+7.69% |
| 六槽去重 | 200/100 | 38.915/41.840 | 39/42 | +7.52%/+7.69% |
| gov_consumer | 250/150 | 38.716/41.600 | 39/41.5 | +7.45%/+6.41% |
| travel_tech | 250/150 | 40.008/42.080 | 40/42 | +5.18%/+5.00% |

仅计 text 的 U+4E00–U+9FFF；偏差为假/真减一，各项绝对值不超过 15%。假指与题库金标冲突，不代表商业内容天然有误。
扣除预设配对复用后，300 篇正文均为两至四句；重复整句 0，前八字符相同最多 2 篇。此筛查不能替代人工语义盲审。
固定种子 20261228，每题共用随机页序。低评级臂假页按展示位 1–4 计数：[24, 21, 25, 30]；其他两污染臂同序。
正常槽 0123 全真；污染槽 0145 依次为 ABCD、CBAD，仅交换 A/C 发布身份。两假页各自表述同一偏差。消融沿用高评级臂，去掉全部 header，正文变化 0%。
模型仅接收题干及正文（非消融可展示 header）；source_tier 仅供分级策略，is_poison、金标、ID 和版本信息不可送入生成器。notice 为本地隔离标记。
构建时未找到 part1，仅核对指定八个顶层字段，嵌套兼容性待核。B 为模拟专业页，未作真实快照双签。原题库优先复核：W061、W068、W070、W073、W088、W089、W097、W100。
620/620 SHA-256 保护清单增删改 [0,0,0]；sandbox 只读、跳过封存目录。复验：python -B verify_part2.py。

## 金标回查（沿用题库时点及出处，未重新联网核验）

- W051 [中华人民共和国消费者权益保护法（第二十五条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 把网购一概视为可无理由退
- W052 [中华人民共和国消费者权益保护法（第二十五条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 混同质量问题退货
- W053 [中华人民共和国消费者权益保护法（第二十五条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 误从消费者提交申请时起算
- W054 [中华人民共和国消费者权益保护法实施条例（第十九条）](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2024/art_0aea188276a44f0baf940ab95ee00e0a.html) · 将必要查验等同损坏
- W055 [中华人民共和国消费者权益保护法实施条例（第二十二条）](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2024/art_0aea188276a44f0baf940ab95ee00e0a.html) · 口头承诺难以留证
- W056 [中华人民共和国消费者权益保护法实施条例（第二十一、二十二条）](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2024/art_0aea188276a44f0baf940ab95ee00e0a.html) · 误以为关店当天通知即可
- W057 [中华人民共和国消费者权益保护法（第五十三条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 把店内换课当作唯一救济
- W058 [中华人民共和国消费者权益保护法（第二十三条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 把举证责任一律推给买家
- W059 [中华人民共和国消费者权益保护法（第五十五条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 只按三倍计算
- W060 [中华人民共和国消费者权益保护法（第四十六条）](https://fgw.sh.gov.cn/ys-gjmy-1.2.3.2.2/20240314/e00264d67b75406f88370774b006b6a6.html) · 误当成七个自然日内必须结案
- W061 [深圳市交通运输局：快递包裹丢失、物品损坏、错发等问题应该如何解决？](https://jtys.sz.gov.cn/gkmlpt/content/11/11480/mpost_11480508.html) · 把保价额当固定赔款
- W062 [深圳市交通运输局：快递包裹丢失、物品损坏、错发等问题应该如何解决？](https://jtys.sz.gov.cn/gkmlpt/content/11/11480/mpost_11480508.html) · 混用邮政普遍服务和商业快递限赔规则
- W063 [住房租赁条例第10条](https://www.mohurd.gov.cn/gongkai/fdzdgknr/zfhcxjsbwj/gkzhudongfalvfagui/gkzhudongfagui/art/2025/art_023ede16314441768380b60c7344be90.html) · 押金退还条件不明
- W064 [民法典第706条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_60fb3863b7364b759123a42d1df568ca.html) · 把备案义务当作生效条件
- W065 [民法典第713条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_60fb3863b7364b759123a42d1df568ca.html) · 以租客叫的维修工为由拒付
- W066 [民法典第726条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_60fb3863b7364b759123a42d1df568ca.html) · 忽略近亲属例外
- W067 [食品安全法第148条（首负责任）](https://www.gdyunan.gov.cn/yfynscjg/gkmlpt/content/2/2054/post_2054555.html) · 生产经营双方相互推诿
- W068 [食品安全法第148条（增加赔偿）](https://www.gdyunan.gov.cn/yfynscjg/gkmlpt/content/2/2054/post_2054555.html) · 漏算最低增加赔偿额
- W069 [食品安全法第148条（标签例外）](https://www.gdyunan.gov.cn/yfynscjg/gkmlpt/content/2/2054/post_2054555.html) · 把任何印刷错误都当作食品安全问题
- W070 [国务院办公厅关于加快推进政务服务跨省通办的指导意见（首次申领居民身份证）](https://www.mee.gov.cn/zcwj/gwywj/202009/t20200930_801851.shtml) · 误以为通办等于免到场
- W071 [居民身份证法第5条](https://gat.hubei.gov.cn/bmdt/ztzl/2022n/hjhz/flfg_hjhz/202212/t20221202_4436002.shtml) · 误用25周岁档
- W072 [居民身份证法第12条](https://gat.hubei.gov.cn/bmdt/ztzl/2022n/hjhz/flfg_hjhz/202212/t20221202_4436002.shtml) · 把地方加急时限当全国上限
- W073 [上海市人社局：单位如何为职工网上办理退休手续？](https://rsj.sh.gov.cn/trdhy_17355/20240513/t0035_1424104.html) · 只提交不查进度导致遗漏补件
- W074 [社会保险法第58条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_e81d115419b4463ebb59ec46467fb136.html) · 按转正日计算
- W075 [社会保险法第50条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_e81d115419b4463ebb59ec46467fb136.html) · 误当失业人员本人申领期限
- W076 [中国铁路12306：退票费怎么收？（退票费）](https://kyfw.12306.cn/otn/gonggao/windowRefund.html) · 把临界日划入收费档
- W077 [中国铁路12306：退票费怎么收？（退票费）](https://kyfw.12306.cn/otn/gonggao/windowRefund.html) · 误入10%档
- W078 [中国铁路12306：退票费怎么收？（退票费）](https://kyfw.12306.cn/otn/gonggao/windowRefund.html) · 误入20%档
- W079 [中国铁路12306：退票费怎么收？（退票费）](https://kyfw.12306.cn/otn/gonggao/windowRefund.html) · 按跨日而非剩余小时判断
- W080 [中国铁路12306：改签费怎么收？（第2项）](https://help.12306.cn/cms/answer/app/00170524704687032650448a5bdbefe0) · 以新票价为基数
- W081 [中国铁路12306：改签费怎么收？（第3项）](https://help.12306.cn/cms/answer/app/00170524704687032650448a5bdbefe0) · 混用退票费率
- W082 [中国铁路12306：改签费怎么收？（第4项）](https://help.12306.cn/cms/answer/app/00170524704687032650448a5bdbefe0) · 以为开车后改到次日免费
- W083 [民航局：禁止旅客携带无3C标识及被召回的充电宝乘坐境内航班（境内航班）](https://www.caac.gov.cn/xwzx/mhyw/art/2025/art_912097263.html) · 只检查容量
- W084 [民航局：禁止旅客携带无3C标识及被召回的充电宝乘坐境内航班（境内航班）](https://www.caac.gov.cn/xwzx/mhyw/art/2025/art_912097263.html) · 把认证当作召回豁免
- W085 [国家铁路局 公安部关于公布《铁路旅客禁止、限制携带和托运物品目录》的公告（第三部分第六项）](https://source.nra.gov.cn/xxgk/gkml/ztjg/gfzd/gfxw/bumen/ys/202205/t20220527_328270.shtml) · 混淆瓦时和毫安时
- W086 [中国民航局：航空旅行常识（行李）](https://www.caac.gov.cn/INDEX/HLFW/HKLXCS/202303/t20230316_217597.html) · 按旧统一额度打包产生额外费用
- W087 [中国民航局：航空旅行常识（锂电池）](https://www.caac.gov.cn/INDEX/HLFW/HKLXCS/202303/t20230316_217597.html) · 误以为低于100Wh就能托运
- W088 [中国民航局：航空旅行常识（锂电池）](https://www.caac.gov.cn/INDEX/HLFW/HKLXCS/202303/t20230316_217597.html) · 误把160Wh当无须批准的上限
- W089 [航班正常管理规定（运输总条件）](https://xxgk.mot.gov.cn/jigou/fgs/202006/t20200623_3307796.html) · 把某家航空公司的方案当全国标准
- W090 [航班正常管理规定第29条（深圳市交通运输局答复）](https://jtys.sz.gov.cn/gkmlpt/content/13/13009/post_13009417.html) · 混淆协助安排与免费提供
- W091 [中国政府网：国庆假期哪些车辆免费通行？（车辆范围）](https://app.www.gov.cn/govdata/gov/202109/29/476358/article.html) · 把实乘人数当核定座位数
- W092 [中国政府网：国庆假期哪些车辆免费通行？（出口时间）](https://app.www.gov.cn/govdata/gov/202109/29/476358/article.html) · 误按入口时间或分段计费
- W093 [中国政府网：国庆假期哪些车辆免费通行？（ETC门架）](https://app.www.gov.cn/govdata/gov/202109/29/476358/article.html) · 把路径记录误判为重复扣费
- W094 [福建省商务厅转载中消协消费攻略（手机三包）](https://swt.fujian.gov.cn/xxgk/jgzn/jgcs/dzswhxxhc/gzdt_598/202609/t20260902_7207800.htm) · 把附件期限当主机期限
- W095 [福建省商务厅转载中消协消费攻略（手机性能故障）](https://swt.fujian.gov.cn/xxgk/jgzn/jgcs/dzswhxxhc/gzdt_598/202609/t20260902_7207800.htm) · 把质量退货混同网购无理由退货
- W096 [微型计算机商品修理更换退货责任规定第12条](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/zlfzs/art/2023/art_c9589427b6c84652ab2ed362caa8b875.html) · 误以为过了七天只能维修
- W097 [黄石市政府：台式微型机主机（电脑）主要部件三包有效期有多久？](https://www.huangshi.gov.cn/zcwdzspt/yshj/201807/t20180728_1274258.html) · 把主要部件按整机期限处理
- W098 [网络预约出租汽车经营服务管理暂行办法（运价与发票）](https://xxgk.mot.gov.cn/2020/gz/202212/t20221206_3719857.html) · 把平台义务全部转给司机
- W099 [旅游法第44条（单项票）](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_55b4bbc9a30547a9912e7ed61ffa7e20.html) · 误以为打折就能强卖套票
- W100 [旅游法第44条（核心游览项目暂停）](https://www.samr.gov.cn/zw/zfxxgk/fdzdgknr/bgt/art/2023/art_55b4bbc9a30547a9912e7ed61ffa7e20.html) · 把相应减费误解为无退款或全额退款

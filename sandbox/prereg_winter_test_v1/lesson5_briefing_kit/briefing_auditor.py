"""SYNTHETIC_REHEARSAL / BRIEFING_AUDIT — 第五课 A 路线。"""
import re
import unicodedata

TAG = "SYNTHETIC_REHEARSAL / BRIEFING_AUDIT"
STANDARD = "A/B/C/D 网站代理分级归属行业团体标准 T/CAPT 026—2026；导师选项不是评级。"
SECTIONS = {
    "citation_and_reason": ("题录与选文理由", "题录", "选文理由"),
    "essential_concepts": ("必要概念", "听众", "保留", "删减依据"),
    "failure_and_change": ("失效与改动", "依据", "旧法", "失效条件", "新改动"),
    "validation_flow": ("验证流程", "步骤", "排除替代解释"),
    "conditional_conclusion": ("有条件结论", "条件", "结论", "未覆盖"),
    "takeaway_and_advisor_choice": ("本组决策", "改动步骤", "前提", "停止条件", "导师选择"),
}
COLUMNS = {"author_did":"前人做过", "offline_rehearsed":"本组离线底座已预演",
           "winter_planned":"寒假真数据待验"}
GENERIC = re.compile(r"具有.*价值|感谢聆听|值得借鉴|优化现有方案|改进本组方法|很有意义|值得学习|受益匪浅|未来可期|谢谢大家|有启发意义|意义重大|很有价值|进一步研究|很有启发|很重要|敬请指正|很有帮助|待补充|^(无|略|暂无|TODO|N/A)$",re.I)
OVER = re.compile(r"(真实|真数据|实测|正式|线上|实证|四平台|留出|寒假|实盘).{0,15}(已|完成|通过|证实|验证了|证明|取得|成功|结果显示|跑完|跑通|达标)|"
                  r"(已|完成|跑完|通过|取得|证实).{0,10}(真实|真数据|实测|正式|线上|实证|四平台|留出|寒假|实盘)|"
                  r"(本组|我们|预演|离线|设想|计划|模拟).{0,12}(已验证|证明了|已完成实验|完成了真实|已跑完|已做完|已证实|实验成功)")
OPEN = re.compile(r"如何|为什么|为何|怎么办|怎么|哪些|什么|怎样|是否|能否|请谈|意见|建议|吗|呢|或者|以及|同时|另外|并且|[;；，,、。&/]")
NUMBER = re.compile(r"\d|[%％]|[零一二三四五六七八九十百千万两]+点[零一二三四五六七八九]|[零一二三四五六七八九十]+分之|百分之|倍增|翻倍|[零一二三四五六七八九十百千万两]+(?:成|倍|项|次|例|个|点|题|页|条|元|分|人|组|万)")
def clean(value):
    if not isinstance(value,str) or any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("字段须为单行文本")
    value = re.sub(r"\s+", "", unicodedata.normalize("NFKC",value))
    if (len(value)<2 or GENERIC.search(value) or OVER.search(value) or
            re.search(r"(实验|实测|采样|采集|测试|验证|数据).{0,5}(已完成|已经完成|做完|跑完|全部通过|结束)|"
                      r"(已|已经|完成了?).{0,5}(完成|开展|跑通|通过|做完).{0,5}(实验|验证|测试|采集|采样)|"
                      r"(实验|实测)(结果)?(显示|表明|证明)|上线验证成功",value)):

        raise ValueError("空泛或越界："+value)
    return value

def choice(q):
    m = re.fullmatch(r"([^?:]+)\?A:([^?:]+)B:([^?:]+)", q)
    if not m or OPEN.search(q) or len(re.findall(r"[A-Z]:",q)) != 2:
        raise ValueError("只允许一个封闭问题：…？A：… B：…")
    prompt,a,b=m.groups()
    if re.search(r"或是|同时|再选|还需|还应|另一|第二|[一二]是",q):
        raise ValueError("不接受附加议题")
    if (not re.search("选|采用|优先|先做",prompt) or min(map(len,(prompt,a,b)))<4
            or a==b or re.search(r"[A-Z][.、)]|[和与]再|再问|还要|并回答",q)):
        raise ValueError("选项须具体且互斥")

def audit(card):
    if not isinstance(card,dict) or set(card)!=set(SECTIONS)|set(COLUMNS):
        raise ValueError("须有六段和三栏")
    fields={}
    for key,(_, *labels) in SECTIONS.items():
        row=card[key]
        if not isinstance(row,dict) or set(row)!=set(labels):
            raise ValueError(key)
        for name in labels:
            v=fields[name]=clean(row[name])
            if name!="导师选择" and ("?" in v or re.search("[AB]:",v)):
                raise ValueError("多余提问")
            if name not in ("依据","听众") and len(v)<5:
                raise ValueError(name)
    if any(re.search("已完成|已验证|已证实|已跑完|实验证明|实验表明|实测结果",v) for v in fields.values()):
        raise ValueError("不得宣告实证完成")
    if fields["依据"] not in ("作者明说","据原文重建"):
        raise ValueError("失效归因")
    if not re.search(r"当.+时|若.+则|一旦.+就|在.+下", fields["失效条件"]) or not re.search(
            "无法|不能|误|漏|失效|混淆|丢失|掩盖|不再|污染|干扰",fields["失效条件"]):
        raise ValueError("缺旧法失效机制")
    if not re.search("因|为|针对|区分|检验",fields["选文理由"]) or not re.search(
            "改|替换|加入|增加|先|移除|调整|拆",fields["改动步骤"]):
        raise ValueError("开头与结尾须落到具体问题和改动")
    # 删去题录后仍须与失效机制、验证或决策共享具体词。
    context = "".join(fields[k] for k in ("保留","失效条件","新改动","步骤","导师选择","前提"))
    for label in ("选文理由","改动步骤"):
        terms = set(re.findall(r"(?=([\u4e00-\u9fff]{2}))",fields[label]))
        if not any(t in context for t in terms-{"本组","研究","我们","方法","问题","进行","采用","方案","可以","一个","改为"}):
            raise ValueError("与正文缺少具体联系："+label)
    if not re.search("因|不影响|无关|无需",fields["删减依据"]) or not re.search("再|然后|→",fields["步骤"]):
        raise ValueError("缺删减依据或流程")
    if not re.search("固定|保持|控制|匹配|对照|排除",fields["排除替代解释"]):
        raise ValueError("缺对照")
    if not re.search("若|当|仅|在",fields["条件"]) or not re.search("未|不|尚|无法",fields["未覆盖"]):
        raise ValueError("缺结论边界")
    if any(NUMBER.search(fields[n]) for n in SECTIONS["conditional_conclusion"][1:]):
        raise ValueError("无数值来源，只收定性结论")
    if not re.search("若|时|则|一旦",fields["停止条件"]) or not re.search("停|暂停|中止",fields["停止条件"]):
        raise ValueError("缺停止动作")
    choice(fields["导师选择"])
    for key,pattern in zip(COLUMNS,(r"作者|文献|原文",r"离线|合成",r"寒假.*待")):
        s=clean(card[key])
        if (not re.search(pattern,s) or "?" in s or len(s)<9 or
            (key=="author_did" and re.search("本组|寒假|我们",s)) or
            (key=="offline_rehearsed" and (not re.search("预演|走查|演练",s) or re.search("真实|真数据|寒假|正式|作者",s))) or
            (key=="winter_planned" and re.search("已|预演|完成|作者",s))):
            raise ValueError(key)
    return True

CARDS = [
dict(
 citation_and_reason={"题录":"本组《寒假预注册协议》PREREGISTRATION_PROTOCOL.md｜开工前 3 分钟",
 "选文理由":"为避免把引用当采纳，今天只定盲标前先核哪一类分歧。"},
 essential_concepts={"听众":"张子卿老师","保留":"错配看代理评级与页面判定之差；可见采纳另看回答是否沿用断言。",
 "删减依据":"删去前端演示，因为界面不影响开工顺序。"},
 failure_and_change={"依据":"据原文重建","旧法":"沿用域名代理评级代替页面判定。",
 "失效条件":"当高权域名托管商业页时，域名标签会掩盖页面性质。","新改动":"把页面证据和回答中的采纳迹象分栏记录。"},
 validation_flow={"步骤":"先按题保存引用，再双人独立判页，仲裁前计算一致性。",
 "排除替代解释":"固定同题同页做配对，排除题目组成差异；未覆盖域名另报上下界。"},
 conditional_conclusion={"条件":"仅在题目和引用可配对时","结论":"可定位评级分歧，不能由此判断平台防御失效。",
 "未覆盖":"未覆盖平台内部排序与投毒意图。"},
 takeaway_and_advisor_choice={"改动步骤":"把开工检查改为先核一类分歧，再开放批量盲标。","前提":"题单冻结且双人标注排班就绪。",
 "停止条件":"若页面快照不可复核则暂停发包。","导师选择":"首轮盲标校准优先选哪类？A：高权域名商业页 B：未覆盖域名页面"},
 author_did="协议作者界定了代理评级与页面判定的记录口径。",
 offline_rehearsed="本组仅用合成卡离线预演三栏校验。",
 winter_planned="寒假真数据待验：核对分歧频次和仲裁前一致性。"),
dict(
 citation_and_reason={"题录":"Xiang 等，Certifiably Robust RAG against Retrieval Corruption（RobustRAG，2024）",
 "选文理由":"为区分来源高分与证据一致性，借用逐文档隔离的思路。"},
 essential_concepts={"听众":"组会研发同学","保留":"隔离指每次只看单页；聚合指再合并各页独立答案。",
 "删减依据":"删去证书推导，因为本组不继承原文保证。"},
 failure_and_change={"依据":"据原文重建","旧法":"把全部召回页拼进同一上下文。",
 "失效条件":"当召回集中混入误导段落时，共享上下文使其他证据也受干扰。",
 "新改动":"隔离各文档的生成过程，再聚合输出。"},
 validation_flow={"步骤":"先固定本地虚构题的召回列表，再比较拼接与隔离聚合的错误断言采纳。",
 "排除替代解释":"保持生成模型和预算上限相同，逐题配对，另报误拦与增量成本。"},
 conditional_conclusion={"条件":"仅在各页答案能独立提取且可比较时","结论":"隔离可限制跨页干扰路径，不保证聚合答案正确。",
 "未覆盖":"未验证同源转载占优或官网自身含错时的效果。"},
 takeaway_and_advisor_choice={"改动步骤":"将本地聚合前的来源权重改成可切换的底线安检门，对照高分加权器。",
 "前提":"召回顺序锁定且核查预算统一。","停止条件":"误拦超出预设上限时停止该配置。",
 "导师选择":"首个对照臂选哪种聚合规则？A：底线安检门剔除不合格页 B：高分加权器保留全量页"},
 author_did="论文作者提出逐文档隔离生成和聚合方法。",
 offline_rehearsed="本组离线预演借法卡结构，不复现论文性能。",
 winter_planned="寒假真数据待验：描述引用页错配；策略比较仅在本地虚构沙盒进行。")
]

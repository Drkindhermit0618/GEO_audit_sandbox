"""EMPTY_FIGURE_SPEC_ONLY / SYNTHETIC_REHEARSAL"""
import re
import sys

EVENTS = []


def offline(event, args):
    if event.startswith("socket."):
        EVENTS.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
TAG = __doc__
STANDARD = "A/B/C/D 信源分级归属行业团体标准 T/CAPT 026—2026；网站代理评级与页面判定分列。"
SCOPE = "趋势、地图及 AI 作图暂未纳入本包。"
FIELDS = ("figure_id judgment_task preferred_chart rejected_chart rejection_reason "
          "x_axis_and_unit y_axis_and_unit point_unit grouping_and_color denominator "
          "uncertainty_definition sample_size_rule forbidden_claims").split()
LABELS = "图号 判断任务 首选图 放弃图 放弃理由 横轴与单位 纵轴与单位 观察单位 分组与颜色 分母 不确定性 样本量规则 不能推出".split()
FAMILIES = {
    "distribution": r"小提琴|云雨|直方|箱线|violin|raincloud|histogram|boxplot",
    "correlation": r"散点|二维分箱|scatter|hexbin",
    "comparison": r"点图|连点|柱状|条形|paired|dot|bar",
    "composition": r"堆叠|堆积|stacked|单饼图",
}
RULES = [
    "排名不用双饼或多饼；雷达面积不能充当总分。",
    "分类柱与连续区间直方图不可互换；计数与相关系数不可共用色标。",
    "先声明观察单位、分母、样本量和误差线定义；明确不能推出的结论。",
    "只写待检验问题，不陈述已观测结果。相关不代表因果。",
]
CI = "计划按题聚类 Bootstrap（种子 0），误差线为 95% 百分位置信区间"
CARDS = [
    dict(zip(FIELDS, row, strict=True)) for row in [
        ("Fig 1", "composition+comparison", "百分比堆叠柱＋低质信源错配率点图",
         "四并排饼图", "跨平台扇区缺少共同基线，难以排名",
         "豆包、DeepSeek、腾讯元宝、千问（平台）", "构成比、错配率（%）",
         "每点为一个平台的题内错配率均值", "等级用固定离散色；点形区分平台",
         "构成按题内已评级引用等权汇总；错配分母为题内代理 A/B 引用，分子为其中页面降级者",
         "构成不画误差线；点图"+CI, "标注有效题数和引用数，零分母题另计，U 类另报占比及最优/最差界",
         "引用不等于采纳；错配不等于投毒或防御失效"),
        ("Fig 2", "comparison", "同题成对连点图", "单一总分柱状图",
         "总分抹去同题变化方向及策略间取舍", "无防御、底线拦截、高分加权（策略）",
         "错误断言采纳（否/是，二元）", "每点为同一题在一种策略下的判定",
         "同题连线，策略分色，虚构 H/L 情境分面", "每情境三策略均有效的共同题集",
         "原始配对点不画误差线；汇总率差"+CI, "逐情境列完整配对题数和缺失数",
         "本地抗投毒演练不能外推为商业平台防御效果"),
        ("Fig 3", "distribution", "小提琴图或云雨图", "中位数柱状图",
         "单个中位数可能掩盖双峰与两极分化", "评分维度（类别）", "人工评分减自动判分（分）",
         "每点为一份回答在一个维度的配对分差", "维度分面，评分量表用离散色区分",
         "同量表同维度具备双评分的回答", "不画误差线；宽度表示核密度而非置信区间",
         "各组列配对回答数、题数与缺评数", "分差集中不能证明判分可互换"),
        ("Fig 4", "correlation", "二维分箱或散点图", "因果路径图",
         "观察性关联没有干预识别依据", "题内代理 A/B 引用占比（%）", "题内评级错配风险（%）",
         "每点为一个平台对一道题的回答", "平台分面；分箱色深仅编码回答计数",
         "横轴为已评级引用，纵轴为代理 A/B 引用，其中页面降级计入分子",
         "不画误差线；仅描述联合分布", "报告有效题数、回答数、空分母数和 U 类上下界",
         "相关不是因果，不能据此推断平台内部机制"),
    ]
]


def audit(card):
    """Return all structural violations; chart names use the controlled vocabulary."""
    if not isinstance(card, dict):
        return ["card"]
    errors = [k for k in FIELDS if not isinstance(card.get(k), str) or
              card[k].strip().lower() in {"", "-", "无", "待定", "未知", "tbd", "n/a", "none"}]
    if errors:
        return errors
    tasks = card["judgment_task"].split("+")
    chart = card["preferred_chart"].lower()
    plan = " ".join(card[k] for k in ("preferred_chart", "grouping_and_color",
                                      "x_axis_and_unit", "y_axis_and_unit")).lower()
    if len(set(tasks)) != len(tasks) or any(
            t not in FAMILIES or not re.search(FAMILIES[t], chart) for t in tasks):
        errors.append("judgment_task")
    if chart.strip() == card["rejected_chart"].strip().lower():
        errors.append("rejected_chart")
    if re.search(r"多.*饼|双.*饼|并排.*饼|[二两三四2-9].*饼|(?:multi|dual|two).*pie", plan):
        errors.append("multiple_pies")
    if re.search("雷达|radar", plan):
        errors.append("radar_area")
    bar = re.search("柱状|条形|bar", chart)
    hist = re.search("直方|histogram", chart)
    if (bar and (hist or "distribution" in tasks or re.search("连续区间|分箱", plan))
            or hist and ("distribution" not in tasks or re.search("类别|分类|平台", card["x_axis_and_unit"]))):
        errors.append("bar_histogram")
    if (re.search("计数|数量|count", plan) and re.search("相关系数|correlation", plan)
            and not re.search("独立色标|分开色标|separate scales", plan)):
        errors.append("color_scale")
    u = card["uncertainty_definition"].lower()
    if not re.search(r"(?:不画|无|不设|不使用)误差线|置信区间|标准差|标准误|四分位|bootstrap|\b(?:ci|sd|se)\b|no error bars", u):
        errors.append("uncertainty_definition")
    prose = " ".join(card[k] for k in FIELDS if k != "forbidden_claims").lower()
    if re.search(r"已(?:经)?(?:观测|发现|证明|验证|测得|降低|提升)|(?:实验|实测|结果|数据|研究)(?:结果)?(?:表明|显示|证实|发现)|显著(?:高|低|降|上|提|改)|(?:率|降低|提高|下降|提升|达到)(?:为|了)?\s*\d+(?:\.\d+)?%|we (?:found|observed)|results? (?:show|demonstrate)", prose):
        errors.append("observed_result")
    if re.search("趋势|地图|ai作图|ai 作图|trend|map", chart):
        errors.append("scope")
    return errors


def validate(cards):
    seen = set()
    for card in cards:
        issues = audit(card)
        if issues or card["figure_id"] in seen:
            raise ValueError(issues or "duplicate figure_id")
        seen.add(card["figure_id"])
    if not seen:
        raise ValueError("empty")

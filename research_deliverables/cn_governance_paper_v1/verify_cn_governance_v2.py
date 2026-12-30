"""只读核对中文治理稿 V2；基准为同目录的原稿与核验报告，不联网。"""
from pathlib import Path
from hashlib import sha256
import re
import sys

ROOT = Path(__file__).resolve().parent
V1 = "cn_governance_draft_v1.md"
SOURCE = "verified_cn_regulations_2026.md"
V2 = "cn_governance_draft_v2_verified.md"
HASHES = {
    V1: "f10f8d7211970e455cfc89a817fb505af711cd2166ff60d297a8bb9d46054898",
    SOURCE: "d1a0ff56844fedcf7070e16b7c86527cb2a97b53dd08fccb94093ffdb5aa12bd",
}
LIT = "[VERIFY: 待人工文献核对]"
SIGN = "[待两名核对人人工签核]"
EXCLUDE = "2026 年公开征求意见稿不作现行依据"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(name):
    raw = (ROOT / name).read_bytes()
    digest = sha256(raw).hexdigest()
    if name in HASHES:
        check(digest == HASHES[name], f"{name} SHA-256 不符：{digest}")
    print(name, len(raw), digest)
    return raw.decode("utf-8")


def reference(base, report):
    """从报告第二节逐项取条文组合，保留主体与条号的绑定。"""
    notes = report.split("## 二、建议回填")[1].split("## 三、")[0]
    items = {}
    for num, body in re.findall(r"(?ms)^\d+\. \*\*原稿第 (\d+) 行(.*?)(?=^\d+\. \*\*原稿第 |\Z)", notes):
        items[int(num)] = re.findall(r"(?m)^ +`([^`\n]+)`", body)[0]
    lines = dict(enumerate(base.splitlines(), 1))
    check(set(items) == {i for i, line in lines.items() if "[VERIFY]" in line}, "原稿与报告行号不符")
    check("国信办通字〔2025〕2号" in report and "6.2 内容隐式标识" in report, "标识依据缺失")
    lines[5] = lines[5].replace("通过对照同一条引用在不同位置留下的信息，区分原发布者可以补充的说明和平台可以改进的展示方式。", "若原页已注明合作关系，卡片却未显示，改进对象是引用展示；若原页也未说明，则须先向发布者核实。")
    lines[13] = lines[13].replace("这个例子说明了三次不同的阅读决定。", "")
    lines[29] = lines[29].split("相关研究")[0] + "原生广告识别、新闻转载与平台问责三组研究尚需逐篇核对样本、结论及相反发现。文献出处与页码：" + LIT + "。"
    lines[33] = "《生成式引擎优化（GEO）可信信息传播与信息生态治理规范》（" + items[33].split("（")[0] + "）是中国新闻技术工作者联合会发布的团体标准。[^version] 看一张答案截图时，要分开问：生成提示有没有说明内容怎样产生？商业提示有没有说明推广关系？署名能否指向原发布者？三项分别记录，截图不能证明文件是否带有隐式标识。"
    lines[37] = "|观察问题|依据与条款|适用对象与条件|现场能核对什么|"
    lines[39] = f"|新闻与推广并列|团体标准{items[39]}|主要面向 GEO 服务提供方。第 1 章明确团标不替代法定义务。|对照署名、来源名称和原始链接。转载不自动取得最高等级，卡片保留商业提示是本文建议。|"
    label = items[40].replace("〕2 号", "〕2号").replace("5.6、6.1 条", "5.6、6.1、6.2 条")
    lines[40] = f"|生成提示|{label}|分开核对生成、下载复制导出与传播。用户申请、协议明确义务并留存日志不少于六个月等条件下，可提供不含显式标识的内容。|看交互界面是否持续用文字说明 AI 生成或合成；另查文件元数据中的隐式标识。附录 A.2 对数字水印不做强制要求，不能据此免除元数据标识义务。|"
    lines[41] = f"|展示次序|{items[41]}|先核实是否提供算法推荐服务，再区分鼓励提高透明度与告知、提供选择的义务。|记录默认与展开顺序、公示说明及关闭或非个性化选项。排序本身不能证明付费。|"
    ad = items[42].replace("《广告法》", "《中华人民共和国广告法》")
    lines[42] = f"|推广提示|{ad}|先判断是否构成商业广告，再区分广告主、发布者与平台经营者。大众传播媒介不得以新闻报道形式变相发布广告。|核对广告标识、购买链接和交易证据。竞价排名须与自然搜索结果明显区分，不能把所有品牌提及都算作广告。|"
    medical = items[43].replace("管医疗机构与医疗服务", "医疗机构与医疗服务").replace("管三品一械产品；勿与 2026 年公开征求意见稿混淆", "三品一械产品")
    lines[43] = f"|医疗服务与产品广告（扩展项）|{medical}|医疗服务广告查医疗机构第一名称和《医疗广告审查证明》文号；三品一械广告查批准文号、发布渠道与获审内容。只宣传产品名称的例外不适用于医疗服务。{EXCLUDE}。|普通接驳车问题不适用。即使原广告应标注文号，也不能直接推出引用卡片必须转显。|"
    lines[44] = f"|引用异议|{items[44]}|向境内公众提供生成式服务的提供者与算法推荐服务提供者分别处理相应投诉；违法广告线索另查平台经营者的处置机制。|查入口、处理流程和反馈时限。可见入口不等于已受理，自动回执不等于处理结果。单条来源纠错表单是建议，并非法定必备形式。|"
    lines[46] = "条款据[国内法规与标准核验报告](verified_cn_regulations_2026.md)回填。两名核对人须分别核对采集日与投稿日有效文本，记录官方链接、修订日期、条号、页码、原句、适用主体、触发条件、例外及证据编号，说明条款直接覆盖、部分覆盖、未涉及或尚待判断的理由。双人独立核验结果：" + SIGN + "。"
    lines[48] = "[^version]: " + items[33].split("（")[0] + " 标准封面载 2026 年 8 月 11 日发布、8 月 12 日实施；全国团体标准信息平台登记为现行，发布日期为 8 月 12 日，比封面晚 1 天，公布日期为 8 月 25 日。中国新闻技联【2026】通字第 24 号公告官网正文将编号年份误写为 2024，本文按标准封面与平台登记采用 2026。"
    for fact in ("2026 年 8 月 11 日发布、8 月 12 日实施", "8 月 25 日", "中国新闻技联【2026】通字第 24 号", "2024"):
        check(fact in items[33] and fact in lines[48], "版本脚注不符：" + fact)
    for i, line in lines.items():
        if "10,000" in line:
            lines[i] = "4. 平台差异只比较双方都有有效分母的同题记录。为保留同一题各平台回答之间的关联，按题有放回抽样，每次带上该题全部平台记录。重复 10,000 次，以差值的 2.5% 和 97.5% 分位数作为 95% 抽样区间的两端。固定随机种子为 20270103，便于复算。"
    lines[117] = lines[117].split("；规范依据")[0] + "。" + items[117].replace("〕2 号", "〕2号")
    return list(lines.values())


def verify(actual, expected):
    rows = actual.splitlines()
    check(len(rows) == len(expected), "增删行，请复核全文及新增引文")
    for n, token in ((29, LIT), (46, SIGN), (43, EXCLUDE)):
        check(token in rows[n-1] and actual.count(token) == 1, f"第 {n} 行缺失或重复：{token}")
    check(actual.count("征求意见稿") == 1 and actual.count("[VERIFY") == 1, "草案或待核标记异常")
    check(actual.partition("GEO")[0].endswith("生成式引擎优化（Generative Engine Optimization, "), "GEO 首现不完整")
    # 固定发布快照，避免只查关键词而漏掉错配、反向结论或表外新增引用。
    for n, (got, want) in enumerate(zip(rows, expected), 1):
        check(got == want, f"第 {n} 行偏离核验版：应为 {want}\n实际 {got}")


if __name__ == "__main__":
    try:
        verify(read(V2), reference(read(V1), read(SOURCE)))
    except (OSError, ValueError, IndexError) as error:
        sys.exit(f"FAIL: {error}")
    print("100% PASS | 9/9 regulatory positions | L29/L46 pending | full text matched")

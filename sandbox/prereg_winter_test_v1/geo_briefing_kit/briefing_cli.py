"""离线简报。所有可选汇总与输出均限本包子路径。"""
import sys
sys.dont_write_bytecode = True
EVENTS = []


def offline(event, args):
    if event.startswith("socket."):
        EVENTS.append(event)
        raise PermissionError(event)


sys.addaudithook(offline)
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import stat

KIT = Path(__file__).absolute().parent
ROOT = KIT.parents[2]
BASE = {
    "protocol": KIT.parent / "PREREGISTRATION_PROTOCOL.md",
    "route": KIT.parents[1] / "runs/route_b_summary/ROUTE_B_MASTER_REPORT.md",
    "master": KIT.parent / "suite_master_check_kit/example/master_report.json",
}
FIELDS = {"status": ("完成节点", "completed"), "stats": ("错采率", "wrong_rate"),
          "audit": ("复核引用", "reviewed")}
MAN = "briefing_manifest.json"
WAIT = "待寒假正式实验补齐"
NAMES = {a+"."+b for a in ("advisor_brief", "defense_card") for b in ("md", "html")}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def checked(path, local=True):
    p = Path(path)
    require(".." not in p.parts and not str(p).startswith(("\\", "//"))
            and not (p.drive and not p.is_absolute()), "路径穿越或网络路径")
    p = p.absolute()
    require(p != KIT and p.is_relative_to(KIT if local else ROOT), "路径超出范围")
    for q in (*reversed(p.parents), p):
        require(not re.search(r'[:~\\]|[ .]$', q.name) and not q.is_reserved(), "路径别名")
        require(not q.is_symlink(), "拒绝符号链接")
        try:
            st = q.lstat()
        except FileNotFoundError:
            continue
        require(not getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "拒绝重解析点")
        require(stat.S_ISDIR(st.st_mode) or
                (stat.S_ISREG(st.st_mode) and st.st_nlink == 1), "特殊文件或硬链接")
    require(p.resolve() == p, "路径别名")
    return p


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False)+"\n").encode()


def match(pattern, source):
    m = re.search(pattern, source, re.M)
    require(m, "缺少证据："+pattern)
    return m.groups()


def extract(protocol, route, master):
    standard, = match(r"沿用行业团标 (T/CAPT \d+—\d+)", protocol)
    refs, blind = match(r"四平台 ([\d,]+) 条引用另行双盲复核 (\d+) 条", protocol)
    cap, fuse = match(r"默认 --cap (\d+)、--fuse (\d+)", protocol)
    size, = match(r"新建 (\d+) 个互异事实单元", protocol)
    threshold, = match(r"四元组 Jaccard ≥([\d.]+)", protocol)
    plan, = match(r"双模 ([\d,]+) 次，不重试", protocol)
    qc, = match(r"二者均须 ≥([\d.]+)", protocol)
    for term in ("仅授权保管员接触答案", "先对账", "两人核实并冻结", "供应侧硬限额"):
        require(term in protocol, term)
    calls, cost = match(r"^\|8 · 仿真\|0\|0\.0+\|(\d+)\|([\d.]+)\|", route)
    recovered, = match(r"auto 恢复(\d+)次，均为假多数", route)
    n, errors, conflicts = match(r"^\|(90)\|W2_oracle\|polluted\|\d+\|(\d+)\|\d+\|(\d+)\|", route)
    require("不再据此宣称独立泛化或平台失效" in route, "缺开发边界")
    m = json.loads(master)
    require(m["ok"] is True and m["passed"] == m["total"] and
            not any((m["failed"], m["skipped"], m["socket_events"], m["api_calls"],
                     float(m["cost_cny"]))), "总检不全绿")
    return dict(standard=standard, refs=refs, blind=blind, cap=cap, fuse=fuse,
                size=size, threshold=threshold, plan=plan, qc=qc, calls=calls, cost=cost,
                n=n, errors=errors, conflicts=conflicts,
                recovered=recovered, suites=len(m["suites"]), passed=m["passed"],
                socket=m["socket_events"])


def winter(key, raw, path):
    label, field = FIELDS[key]
    data = json.loads(raw)
    require(isinstance(data, dict), "须为汇总对象")
    synthetic = (data.get("synthetic") is not False or data.get("mode") != "REAL"
                 or re.search("synthetic|mock|fixture|demo|合成|演练|模拟",
                              str(path.relative_to(KIT))+json.dumps(data, ensure_ascii=False)
                              .replace('"synthetic": false', ''), re.I))
    value = data.get(field)
    if value is None:
        result = WAIT
    elif key == "stats":
        require(type(value) in (int, float) and 0 <= value <= 1, "错采率须为比例")
        result = str(value)+"（比例）"
    else:
        require(type(value) is int and 0 <= value <= 10**9, "计数须为非负整数")
        result = str(value)
    return label+"："+result, bool(synthetic)


def collect(optional):
    raw, sources, progress = {}, {}, {}
    for key, path in {**BASE, **optional}.items():
        p = checked(path, key not in BASE)
        if key in FIELDS:
            require(p.suffix.lower() == ".json" and p.name.lower() != MAN, "只读汇总 JSON")
        content = p.read_bytes()
        raw[key] = content.decode("utf-8-sig")
        mode = "只读基线"
        if key in FIELDS:
            progress[key], syn = winter(key, raw[key], p)
            mode = "只读合成或未认证" if syn else "只读 REAL 声明"
        sources[key] = dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(content), mode=mode)
    facts = extract(*(raw[k] for k in BASE))
    marker = ("合成演练数据（SYNTHETIC）或未认证输入，整组不作正式成绩"
              if any("合成" in s["mode"] for s in sources.values()) else
              "正式进展（按提供方 REAL 声明，待人工确认）" if optional else WAIT)
    facts["marker"] = marker
    facts["progress"] = "；".join(progress.get(k, v[0]+"："+WAIT) for k, v in FIELDS.items())
    return facts, sources


CSS = """
@page{size:A4;margin:14mm}
*{box-sizing:border-box}
body{max-width:185mm;margin:auto;padding:24px;color:#163144;background:#f2f5f6;
font:15px/1.55 system-ui,sans-serif}
main{background:white;border-top:6px solid #087668;padding:5%}
header{letter-spacing:.12em;color:#08665d;font-weight:bold}
h1{font-size:1.65em;margin:.4em 0}
h2{font-size:1.08em;color:#075e58;margin:1em 0 .2em}
p{margin:.2em 0}
aside{border-left:4px solid #cd8224;background:#fff6e5;padding:.6em}
table{width:100%;border-collapse:collapse;margin:.6em 0}
th,td{padding:.4em;border-bottom:1px solid #abc;text-align:left}
th:first-child{width:29%}
section,tr,aside{break-inside:avoid}
footer{margin-top:1em;font-size:.84em;color:#465963}
@media print{body,main{background:white;padding:0;margin:0;max-width:none}
body{font-size:10.5pt;line-height:1.42}h2{break-after:avoid}table{break-inside:avoid}}
"""


def render(f):
    out = {}
    for card in (False, True):
        name = "defense_card" if card else "advisor_brief"
        title = "大创复审｜答辩事实速查卡" if card else "张子卿老师｜三分钟进度简报"
        banner = ("已实测基线事实只限开发集 · 离线工程准备就绪状态只看总检 · "
                  "寒假待执行项另列。"+f["marker"])
        sections = [
            ("已实测基线事实｜路线 B",
             "旧场主分析：网站筛选（W2_oracle）在 {n} 道污染题中错采 {errors} 次、冲突 {conflicts} 次。"
             "路线 B 新增 {calls} 次响应，按用量折算 ¥{cost}，不是账单。"
             "对原先三票各异且最终冲突的案例做离线重放，自动分级方案有 {recovered} 次重新形成多数，"
             "却全选了错答案。票数集中不等于更准；重放不是新增实跑。"),
            ("离线工程准备就绪状态｜既有总检快照",
             "{suites} 个套件，{passed} 项测试通过，网络事件 {socket}，未调用模型。"
             "这说明工具能跑，不说明防御有效，也不含本包新测。")]
        if card:
            sections.insert(0, ("原创贡献边界",
                "A/B/C/D 分级源自行业团体标准 {standard}，不是团队发明。团队原创工作："
                "四平台 {refs} 条引用错配实测（预注册范围，非完采证明）、本地受控抗投毒压测、"
                "去捷径基准与适用边界发现。网站评级不能替代逐页核实。"))
        sections.extend([
            ("寒假防错清单｜计划不是支出",
             "独立新建 {size} 题，双模型计划 {plan} 次。默认封顶 ¥{cap}、熔断 ¥{fuse}；"
             "下一笔预留会超线就停，缺用量先对账，不自动重发。供应方也须设硬限额。"),
            ("防泄漏与复核",
             "对照开发池，连续四字片段相似度达到 {threshold} 就拦截，近义改写另做人工排查。"
             "双人核实并冻结材料，答案仅授权保管员可见。引用抽 {blind} 条双盲复核，"
             "仲裁前 κ 和 α 均须达到 {qc}。"),
            ("寒假待执行项｜"+f["marker"], "{progress}。"),
            ("卡点与下一步",
             "先请负责人核对封存签名、模型价格和限额，再按冻结方案单次验证。"
             "补查正常题是否被误拦，双模型未跑全不下确认结论。")])
        rows = [("常见追问", "事实口径"), ("引用就是采纳？", "不是。另找回答中的采纳证据；U 类报上下界。"),
                ("错配就是投毒？", "不是。商业内容、事实错误和恶意意图须分开。"),
                ("能推到线上吗？", "不能。开发集与封闭沙盒不证明独立泛化或平台失效。")]
        foot = "依据：预注册协议 · 路线 B 开发总账 · 离线总检快照｜逐文件指纹见同目录清单"
        md = ["# "+title, "> "+banner]
        page = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+title+
                '</title><style>'+CSS+'</style><body><main><header>GEO / 研究周报</header>',
                "<h1>"+title+"</h1><aside>"+html.escape(banner)+"</aside>"]
        for head, body in sections:
            body = body.format(**f)
            md.extend(["## "+head, body])
            page.append("<section><h2>"+html.escape(head)+"</h2><p>"+html.escape(body)+"</p></section>")
        if card:
            table = ["|"+a+"|"+b+"|" for a,b in rows]
            table.insert(1, "|---|---|")
            md.append("\n".join(table))
            page.append("<table>")
            for i, row in enumerate(rows):
                tag = "td" if i else "th"
                page.append("<tr>"+"".join(f"<{tag}>{x}</{tag}>" for x in row)+"</tr>")
            page.append("</table>")
        md.append(foot)
        page.append("<footer>"+foot+"</footer></main></body></html>")
        for ext, body in (("md", "\n\n".join(md)), ("html", "\n".join(page))):
            require(not re.search(r'https?:|//|<script|@import|url\s*\(|(?:href|src)\s*=|TODO|TBD|\{\{|\$\{|待填写',
                                  body, re.I), "外链或占位符")
            out[name+"."+ext] = (body+"\n").encode()
    return out


def bundle(optional):
    facts, sources = collect(optional)
    files = render(facts)
    info = dict(tool="geo_briefing_kit/v1", sources=sources, facts=facts,
                outputs={n:sha(b) for n,b in files.items()})
    files[MAN] = encode(dict(info, checksum=sha(encode(info))))
    return files


def inventory(folder):
    for n in NAMES | {MAN}:
        checked(folder/n)
    raw = (folder/MAN).read_bytes()
    info = json.loads(raw)
    checksum = info.pop("checksum")
    require(info["tool"] == "geo_briefing_kit/v1" and checksum == sha(encode(info))
            and raw == encode(dict(info, checksum=checksum)), "清单被修改")
    require(set(BASE) <= set(info["sources"]) <= set(BASE) | set(FIELDS), "来源异常")
    require(info["outputs"] == {n:sha(b) for n,b in render(info["facts"]).items()},
            "登记与内容不符")
    return info


def verify(folder):
    info = inventory(folder)
    expected = bundle({k:ROOT/v["path"] for k,v in info["sources"].items() if k in FIELDS})
    for n,b in expected.items():
        require((folder/n).read_bytes() == b, "来源或产物不符："+n)


def build(folder, optional, force):
    files = bundle(optional)
    paths = {n:checked(folder/n) for n in files}
    existing = {n for n,p in paths.items() if p.exists()}
    if existing:
        require(force and MAN in existing, "已有文件，拒绝覆盖")
        info = inventory(folder)
        for n in existing-{MAN}:
            require(sha(paths[n].read_bytes()) == info["outputs"][n], "保留手动编辑："+n)
    folder.mkdir(parents=True, exist_ok=True)
    for n,p in paths.items():
        with p.open("wb" if n in existing else "xb") as stream:
            stream.write(files[n])
        require(p.read_bytes() == files[n], "回读失败")
    verify(folder)


def main(argv=None):
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="action", required=True)
    for command in ("build", "verify"):
        sub = subs.add_parser(command)
        sub.add_argument("--out", "--output", required=True)
        if command == "build":
            sub.add_argument("--force", action="store_true")
            for key in FIELDS:
                sub.add_argument("--winter-"+key, dest=key)
    args = parser.parse_args(argv)
    try:
        folder = checked(args.out)
        if args.action == "build":
            build(folder, {k:Path(vars(args)[k]) for k in FIELDS if vars(args)[k]}, args.force)
        else:
            verify(folder)
        print(args.action, folder, "OK")
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        print("拒绝：", exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    code = main()
    print("socket=%d API=0 ¥0.00" % len(EVENTS))
    sys.exit(code or int(bool(EVENTS)))

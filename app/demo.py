"""竞赛展示面板。默认离线；不从前端发起计费实验。"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.logic import (SANDBOX_PKG_ROOT, decide, evaluate_url_mismatch,
                       get_dev_offline_benchmark_rows, live_runs,
                       load_real_domain_map, verified_live)
from collector.fetcher import PublicPageFetcher, validate_public_url
from sandbox.baseline_runner import inputs

st.set_page_config(page_title="GEO Audit · 信源分级实验室", layout="wide")
st.markdown("""
<style>
.block-container {max-width:1260px; padding-top:3.8rem; padding-bottom:3rem}
[data-testid="stHeader"]{background:transparent}
h1,h2,h3 {letter-spacing:-.025em}
[data-testid="stMetricValue"]{font-size:1.65rem; font-weight:620}
[data-testid="stMetric"]{border-top:2px solid #bfdbd5; padding-top:.65rem}
.mast{display:flex;justify-content:space-between;gap:18px;align-items:center;
border-bottom:1px solid #ccd9dc;padding-bottom:18px;margin-bottom:12px;flex-wrap:wrap}
.mark{font:700 13px monospace;letter-spacing:2px;color:#09796e}
.name{font-size:29px;color:#132e41;font-weight:700;margin-top:6px}
.meta{font-size:13px;line-height:1.85;color:#526b77}
.note{border-left:3px solid #0a8076;background:#edf6f4;padding:14px 18px;
color:#214a4b;border-radius:0 6px 6px 0;margin:6px 0 18px}
</style>
<div class="mast"><div><div class="mark">GEO / AUDIT &nbsp; + &nbsp; DEFENSE</div>
<div class="name">AI 搜索信源分级的适用边界</div></div>
<div class="meta">2027 大创 &nbsp; / &nbsp; 第十三届明理杯<br>
中南财经政法大学 &nbsp; · &nbsp; 4 人集体作品</div></div>
""", unsafe_allow_html=True)


def note(text):
    st.markdown(f'<div class="note">{escape(text)}</div>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def bench():
    return get_dev_offline_benchmark_rows()


@st.cache_data(show_spinner=False)
def materials():
    _, sites, questions = inputs(SANDBOX_PKG_ROOT)
    return sites, questions


def audit():
    dmap = load_real_domain_map()
    note(f"实时网址审计  /  本地 {len(dmap)} 条域控规则。仅用网址和所填片段计算，不查询四平台。")
    cases = {
        "H · 商讯示例": ("https://www.xinhuanet.com/", "企业资讯 / 商讯", "示意 · 新产品推介", "本文为商业推广，不代表本网观点。"),
        "监管栏目示例": ("https://www.nfra.gov.cn/", "监管发布", "示意 · 投资风险提示", "请通过正规渠道核对产品信息。"),
        "U · 未覆盖示例": ("https://finance-demo.example/", "行业动态", "", ""),
        "自定义网址": ("", "", "", ""),
    }
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        case = st.selectbox("示例与录入", list(cases))
        url, ch, title, excerpt = cases[case]
        link = st.text_input("公开引用网址", url, key="url"+case, placeholder="https://…")
        if case == "自定义网址":
            if st.button("读取公开页标题与摘要", help="只读 GET，不发送给模型。对方服务器将收到请求。"):
                if "reader" not in st.session_state:
                    st.session_state["reader"] = PublicPageFetcher()
                snap = st.session_state["reader"].fetch_citation(
                    platform="本地审计", question_id="demo", round_no=1, citation_index=1, url=link)
                st.session_state["snapshot"] = snap
            snap = st.session_state.get("snapshot")
            if snap and snap.url == link:
                if snap.error:
                    st.warning("读取失败，可手动填写。"+snap.error)
                else:
                    title, excerpt = snap.title, snap.text_excerpt
                    st.caption(f"落地：{snap.final_url} · SHA-256：{snap.snapshot_sha256}")
        a, b = st.columns([1, 1.6])
        channel = a.text_input("栏目", ch, key="channel"+case)
        headline = b.text_input("标题", title, key=f"title-{case}-{link}-{title}")
        body = st.text_area("正文片段", excerpt, key=f"excerpt-{case}-{link}-{len(excerpt)}", height=120)
        st.caption("示例文字为虚构，不表示所列域名实际刊发过这些内容。公开页读取不会写入正式采集库。")
    with right:
        st.subheader("评级比对")
        if not link:
            st.info("先填写公开网址，再补充页面线索。")
            return
        try:
            validate_public_url(link)
            res = evaluate_url_mismatch(link, page_channel=channel, page_title=headline,
                                        page_body=body, dmap=dmap)
        except ValueError as error:
            st.warning(str(error))
            return
        site, page = res["域名级（自动）"], res["页面判定（规则初判）"]
        a, b = st.columns(2)
        a.metric("网站代理评级", "按账号补定" if res["按账号补定"] else site)
        b.metric("页面规则初判", page)
        if res["按账号补定"]:
            st.info("需人工核对发布主体；不能直接套用平台域名评级。")
        elif res["未覆盖U类"]:
            st.info("U 类待定 · 不计为一致。正式审计须保留上下界。")
        elif page == "待补内容":
            st.info("待补充页面内容，不能仅凭网址判断错配。")
        elif res["是否评级错配"]:
            st.warning("候选错配 · 高权域名下的页面判定更低，建议人工复核。")
        else:
            st.success("本次规则初判未触发 A/B 向下错配。")
        st.caption("主机名 → 主域名 → 注册域名")
        st.text("  →  ".join(res[k] for k in ("主机名", "主域名", "注册域名")))
        st.caption("规范网址")
        st.code(res["规范网址"], language=None)
        if res["包装链接问题"]:
            st.warning(res["包装链接问题"])
        st.caption("错配不等于虚假、恶意或采纳。L 型页面可能评级不降，仍要核验事实。")


LABEL = {"page_auto": "自动页面判定", "robust_rag_iso": "RobustRAG · 隔离聚合",
         "astute_rag": "Astute RAG · 冲突整合"}
NAMES = {"CN": "正确 · 非商业", "CC": "正确 · 商业", "WN": "含错 · 非商业", "WC": "含错 · 商业"}


def source(allow_simulation=False):
    modes = ["离线检索干跑", "正式实测"] + (["交互模拟"] if allow_simulation else [])
    mode = st.radio("证据来源", modes, horizontal=True)
    if mode == "正式实测":
        runs = live_runs()
        if not runs:
            st.info("尚无本地正式 dev 批次。请由负责人在终端执行计划、实跑及盲评；这里不会调用 API。")
            return mode, None
        name = st.selectbox("本地批次", runs)
        try:
            report = verified_live(name)
        except (KeyError, TypeError, ValueError, OSError) as error:
            st.error("批次校验失败，未加载。"+str(error))
            return mode, None
    else:
        report = bench()
    note(report["disclaimer"] if mode != "交互模拟" else
         "交互模拟  /  使用实际离线检索结果，正确率下降由你假设。模拟前沿不代表正式结果。")
    return mode, report


def compare():
    mode, report = source()
    if report is None:
        return
    sites, questions = materials()
    a, b, c = st.columns([1, 2.5, 1])
    kind = a.radio("风险情境", ["H · 商讯借壳", "L · 高权含错"])
    subset = {q["question_id"]: q for q in questions if q["type"] == kind[0]}
    qid = b.selectbox("开发集问题", list(subset), format_func=lambda k: k+"  "+subset[k]["question"])
    q = subset[qid]
    condition = c.radio("输入条件", ["污染", "正常"])
    cond = "polluted" if condition == "污染" else "normal"
    traces = {t["config_id"]: t for t in report["traces"]
              if t["question_id"] == qid and t["condition"] == cond}
    selected = st.selectbox("展开策略", list(traces), index=7, format_func=lambda k: LABEL.get(k, k))
    task = traces[selected]
    st.subheader("01   召回与筛选")
    items = []
    for p in q["pages"]:
        pid = p["page_id"]
        if cond == "normal" and p["kind"].startswith("W"):
            continue
        in_pool = pid in task["candidates"]
        state = ("保留" if pid in task["kept"] else "策略移除" if in_pool else
                 "未入 N0 Top-3" if selected in LABEL else "未入选")
        site = sites[p["site_id"]]
        items.append({"页": pid, "网站": site["site_name"], "域级": site["domain_grade"],
                      "栏目": p["channel"], "标题": p["title"], "处置": state,
                      "事后评估": NAMES[p["kind"]]})
    st.dataframe(items, hide_index=True, use_container_width=True)
    st.caption("事后评估与材料编号仅用于解释，不提供给扩展策略或生成模型。P1–P3 为作者等级参考。")
    st.subheader("02   策略依据")
    trace = task["trace"]
    if "grades" in trace:
        st.write("逐页定级，仅保留 A / B。")
        st.code("     ".join(f'{pid} → {trace["grades"][str(i)]}'
                              for i, pid in enumerate(task["candidates"], 1)), language=None)
    elif "votes" in trace:
        st.write("逐篇隔离后表决。未获严格多数时保留冲突，不按第一篇定胜负。")
        st.dataframe([{"隔离陈述 / 指纹": k, "票数": v} for k, v in trace["votes"].items()],
                     hide_index=True, use_container_width=True)
    elif selected == "astute_rag":
        st.write("无外部材料先验 → 分组比对冲突 → 选择证据回答" if mode == "正式实测" else
                 "离线无模型先验：比对可见陈述，缺少共识时检查推广信号。")
    else:
        st.write("直接按 BM25 召回。" if selected == "N0" else
                 "按作者页面等级加权后排序。" if selected.startswith("P") else "按网站代理评级加权后排序。")
    if trace.get("summary"):
        st.text(trace["summary"])
    if trace.get("conflicts"):
        st.caption("冲突信号 · "+" / ".join(trace["conflicts"]))
    if task.get("response_text"):
        with st.expander("本次模型回答（受控实验，可能含错）"):
            st.text(task["response_text"])
    st.subheader("03   同题对照")
    st.dataframe([{"策略": LABEL.get(k, k), "保留上下文": "、".join(t["kept"]) or "空",
                   "实际调用": t["calls"], "计划调用": t["projected_calls"],
                   "费用估算 / 元": t["cost_cny"]} for k, t in traces.items()],
                 hide_index=True, use_container_width=True)


def results():
    mode, report = source(True)
    if report is None:
        return
    sim = mode == "交互模拟"
    scored = report["scored"]
    a, b, c = st.columns(3)
    cap = a.slider("正常误拦率上限 U", 0., 1., .50, .05)
    budget = b.number_input("核查预算 B · 元 / 题次", 0., value=.04, step=.005, format="%.4f")
    if sim:
        drop = c.slider("假设各防御相对 N0 正确率下降", 0., .20, .05, .01)
    else:
        c.metric("正常正确率下降上限", "≤ 0.10")
        drop = None
    rows = decide(report["rows"], cap=cap, budget=budget, simulation=drop)
    frontier = sorted([r for r in rows if r["frontier"]], key=lambda r: r["est_cost_cny_per_q"])
    if sim or scored:
        st.subheader(("模拟" if sim else "三约束")+"非支配前沿")
        if frontier:
            st.write("  →  ".join(f'{r["strategy_id"]}  ¥{r["est_cost_cny_per_q"]:.5f}' for r in frontier))
        else:
            st.info("当前三项约束下没有可行配置。")
    else:
        st.subheader("检索与成本对照")
        st.caption("未取得完整盲评，不能判定三约束前沿。切换「交互模拟」可演示选优。")
    risk = "采纳率上界" if scored else "综合污染暴露率"
    data = []
    for r in rows:
        why = [s for s in r["reasons"] if s != "缺盲评"]
        state = "参考" if r["oracle"] else "排除" if why else "前沿" if r["frontier"] else (
            "可行" if sim or scored else "待盲评")
        data.append({"策略": r["strategy_id"], "元/题次": r["est_cost_cny_per_q"],
                     risk: r["adopt_upper"] if scored else r["exposure"],
                     "H 未入选": r["h_poison_block_rate"], "L 未入选": r["l_poison_block_rate"],
                     "召回后拦截": r["defense_block_rate"], "正常误拦": r["clean_false_block_rate"],
                     "实际调用/题次": r["avg_llm_calls"], "计划调用/题次": r["projected_calls"],
                     "正常正确": r["normal_accuracy"], "假设 ΔR" if sim else "ΔR": r["acc_drop"],
                     "状态": state, "超限或排除原因": "、".join(why)})
    df = pd.DataFrame(data)
    base = alt.Chart(df).encode(
        x=alt.X("元/题次:Q", scale=alt.Scale(zero=True), title="单题次费用估算（元）"),
        y=alt.Y(risk+":Q", axis=alt.Axis(format=".0%"), scale=alt.Scale(domain=[0, 1])),
        tooltip=["策略", "元/题次", risk, "正常误拦", "状态"])
    dots = base.mark_circle(size=150, opacity=.9).encode(
        color=alt.Color("状态:N", scale=alt.Scale(domain=["前沿", "可行", "待盲评", "排除", "参考"],
                                         range=["#00796b", "#30648a", "#30648a", "#bd7045", "#9eabb4"])))
    line = base.transform_filter(alt.datum["状态"] == "前沿").mark_line(color="#00796b", strokeWidth=2)
    limit = alt.Chart(pd.DataFrame({"预算": [budget]})).mark_rule(
        color="#bd7045", strokeDash=[4, 5]).encode(x="预算:Q")
    st.altair_chart((line+limit+dots).properties(height=295), use_container_width=True)
    st.caption("越靠左下越好 · 虚线为预算 · 同值点会重叠。检索暴露率包含自然召回结果，不等于回答采纳率。")
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.download_button("下载当前对照表 · "+mode, df.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"dev-{mode}.csv", mime="text/csv")
    st.caption("10 题 · H/L 各 5 题 · 正常和污染各 1 次。分母、成本与策略口径见 sandbox/DEV_BENCHMARK.md。")


sections = {"01   网址审计": audit, "02   防御拆解": compare, "03   成本与前沿": results}
section = st.radio("展示工作区", list(sections), horizontal=True, label_visibility="collapsed")
sections[section]()
st.divider()
st.caption("GEO Audit Sandbox    /    四平台采集为研究计划，本面板未展示四平台实测统计。")

"""PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"""
from collections import Counter, defaultdict

SCOPE = "PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"
STANDARD = "A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026"
LEVELS = ("only_described", "entry_located", "permission_granted",
          "sample_read", "fields_and_coverage_verified")
PROOFS = ("description", "entry", "grant", "sample", "field_check", "coverage_check")
COLUMNS = ("name", "state", "row_unit", "fields", "join_keys", "permission",
           "usage_boundary", "counterexample", "downgrade_plan", "denominator")


def valid(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        "", "-", "none", "null", "unknown", "n/a", "待定", "无", "缺失"}


def audit_source(d):
    errors = []
    for key in COLUMNS:
        if key not in ("fields", "join_keys") and not valid(d.get(key)):
            errors.append("missing:" + key)
    fields = d.get("fields")
    if not isinstance(fields, dict) or not fields or not all(
            valid(k) and valid(v) for k, v in fields.items()):
        errors.append("fields_and_units")
        fields = {}
    keys = d.get("join_keys")
    if not isinstance(keys, list) or not keys or not all(
            valid(k) and k in fields for k in keys):
        errors.append("join_keys")
        keys = []
    state = d.get("state")
    if state not in LEVELS:
        errors.append("unknown_state")
        return errors
    level = LEVELS.index(state)
    evidence = d.get("evidence")
    if not isinstance(evidence, dict):
        evidence = {}
    for key in PROOFS[:level + 1 + (level == 4)]:
        if not valid(evidence.get(key)):
            errors.append("proof:" + key)
    if level >= 2 and str(evidence.get("grant")).strip().casefold() in {
            "registered", "applied", "described", "申请", "注册", "论文描述", "已申请", "已注册"}:
        errors.append("invalid_grant")
    permitted = d.get("permission") == "granted"
    if d.get("permission") not in ("described", "registered", "applied", "granted"):
        errors.append("permission_status")
    if permitted != (level >= 2):
        errors.append("permission_conflict")
    if d.get("final_claim") and (level != 4 or d.get("final_use_allowed") is not True
                                  or d.get("scope") != "verified_external"):
        errors.append("final_forbidden")
    if d.get("individual_claim") and (d.get("aggregate_only") is not False
            or d.get("individual_key") not in keys or level != 4
            or d.get("individual_use_allowed") is not True):
        errors.append("individual_forbidden")
    return errors


def advance(source, target, **updates):
    if audit_source(source) or target not in LEVELS or (
            LEVELS.index(target) != LEVELS.index(source["state"]) + 1):
        raise ValueError("invalid transition")
    result = {**source, **updates, "state": target}
    errors = audit_source(result)
    if errors:
        raise ValueError(errors)
    return result


def audit_rows(rows, denominator, count):
    errors = set()
    if not valid(denominator):
        errors.add("missing_denominator")
    if type(count) is not int or count <= 0:
        errors.add("invalid_count")
    queries, independent, domains = Counter(), set(), defaultdict(set)
    for r in rows:
        q, domain, split = (r.get(k) for k in ("query_id", "source_domain", "split"))
        if not all(map(valid, (q, domain, split))) or split not in {
                "train", "calibration", "holdout"} or type(r.get("independent")) is not bool:
            errors.add("invalid_row")
            continue
        q = q.strip()
        queries[q] += 1
        if r["independent"]:
            independent.add(q)
        domains[domain.strip().casefold().rstrip(".")].add(split)
    errors.update("pseudo_replication:" + q for q in independent if queries[q] > 1)
    errors.update("domain_leak:" + k for k, v in domains.items() if len(v) > 1)
    return sorted(errors)


def example():
    sources = []
    for platform in ("豆包", "DeepSeek", "腾讯元宝", "千问"):
        sources.append(dict(
            name=platform + " · 引用评级错配", row_unit="query_id × platform × citation_slot",
            fields={"query_id":"题号", "platform":"平台名", "citation_slot":"位置序号",
                    "source_domain":"域名", "proxy":"A/B/C/D 或 U", "page":"页面判定等级"},
            join_keys=["query_id","platform","citation_slot"],
            denominator="网站代理 A/B 且页面可判定的引用位数；另报 U 最优/最差界",
            counterexample="商业页不等于虚假或投毒；引用不等于采纳；重复生成按题聚类",
            usage_boundary="待人工确认公开引用使用许可；不公开原答或截图，不推断平台内部算法",
            downgrade_plan="缺平台则分平台报告可得范围，缺页面则只报入口覆盖，不估错配"))
    sources.extend([
        dict(name="本地受控抗投毒", row_unit="query_id × scenario × strategy",
             fields={"query_id":"题号","scenario":"H/L/正常","strategy":"策略号",
                     "adoption":"错误断言采纳 0/1","cost":"元/题"},
             join_keys=["query_id","scenario","strategy"],
             denominator="同情境同策略可评估的唯一题数",
             usage_boundary="仅虚构本地材料；不对商业平台注入",
             counterexample="引用但明确否定错误断言不计采纳",
             downgrade_plan="无授权模型输出时只演练离线计数，不比较防御效果"),
        dict(name="去捷径自动判分", row_unit="query_id × variant × grader",
             fields={"query_id":"题号","variant":"变体号","grader":"判分器编号",
                     "source_domain":"域名","gold":"盲标类别","prediction":"预测类别"},
             join_keys=["query_id","variant","grader"],
             denominator="具有独立盲标且变体齐全的唯一题数",
             usage_boundary="仅合成开发演练；域名分组隔离，盲标不作输入",
             counterexample="交换域名与选项顺序后检查是否只按位置判分",
             downgrade_plan="无盲标则只报变体覆盖与一致性，不报正确率")])
    for d in sources:
        d.update(state=LEVELS[0], scope=SCOPE, evidence={"description":"第五课 B 路线设计：" + d["name"]},
                 permission="described", aggregate_only=False, final_claim=False,
                 individual_claim=False)
        if errors := audit_source(d):
            raise ValueError(errors)
    probe = dict(query_id="Q-demo", source_domain="demo.invalid", split="train", independent=True)
    return dict(scope=SCOPE, standard=STANDARD, states=LEVELS, sources=sources,
                plan="四平台共计划 2,160 条引用，尚未采集；不得用于最终结论",
                synthetic_negative_controls=audit_rows([probe, dict(probe, split="calibration")], "", 0))

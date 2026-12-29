"""离线核验恢复记录；默认仅写建议清单，--dry-run 仅打印，--copy 另建题库副本。"""
import argparse
import csv
import hashlib
import io
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = "data_sourcing/local_collectors/manual_6_official_recovery.md"
BANK = "daily_data_collection/question_bank_100_verified.csv"
CAAC = "https://www.caac.gov.cn/xxgk/fdzdgknr/"
BATTERY = CAAC + "zfgw/art/2016/art_1484316519.html"
NOTICE = "关于民航旅客行李中携带锂电池规定的公告"
URLS = {
    "W025": "https://www.gov.cn/zhengce/zhengceku/2019-12/03/content_5457853.htm",
    "W086": CAAC + "mhgz/art/2021/art_910220460.html",
    "W087": BATTERY, "W088": BATTERY,
}
TITLES = {
    "W045": "国家医保服务平台APP跨省异地就医备案操作指南",
    "W086": "公共航空运输旅客服务管理规定（交通运输部令2021年第3号）",
    "W087": NOTICE, "W088": NOTICE,
    "W090": "航班延误或航班取消需提供哪些服务？",
}
NOTES = {
    "W025": "第36、68条：保险期间超过一年，犹豫期15个自然日；建议用静态全文替代动态页。",
    "W045": "PDF 第4页：已认定异地急诊抢救者视同已备案，不泛化至普通门诊。",
    "W061": "商业保价快件依约定保价规则赔偿，部分损毁不自动赔足保价额。",
    "W062": "未保价商业快件适用民事规则，不套用邮政三倍上限。",
    "W086": "第6、37、65条：承运人公布行李规则，无统一20公斤免费额。",
    "W087": "备用锂电池仅可随身携带，单独防短路，不得托运。",
    "W088": "120Wh 需航空公司批准，仅随身携带；MH/T 1020-2018 第7.5.1条补证每人最多2块。",
    "W090": "第29条第（二）项：天气致始发地延误，承运人协助安排，旅客自费。",
}


def checked(path, digest):
    # 仅忽略 BOM 和平台换行差异；题、答案或人工结论变化均须重新核准映射。
    text = path.read_text("utf-8-sig")
    if hashlib.sha256(text.encode()).hexdigest() != digest:
        raise ValueError(f"{path} 内容变化，请重新核对逐题证据")
    return text


def recovery(root=ROOT):
    doc = checked(root / SOURCE, "d9a850fc82b0579346e0b4eab50d07cbd600caf7e33125f2af3fb602e25e2203")
    bank = checked(root / BANK, "776eeba4f8e20707fda176ac74aeb1ec966363d52f071391b5ca83bd11ad1fd4")
    rows = {r["question_id"]: r for r in csv.DictReader(io.StringIO(bank))}
    blocks = re.split(r"(?m)^#{3,4} (?:1\.\d )?(?=W\d{3}（CSV)", doc)[1:]
    records = {}
    for block in blocks:
        q = block[:4]
        row = rows[q]
        quotes = re.findall(r"(?m)^> (.+)$", block)
        if q in records or not quotes or "核对结论" not in block:
            raise ValueError(q)
        url = URLS.get(q, row["official_source_url"])
        # W025 不用 SPA 壳的哈希；取静态全文页对应的原始响应哈希。
        source = block.split(url, 1)[1] if q == "W025" else block
        digest = re.search(r"[0-9a-f]{64}", source).group()
        records[q] = dict(url=url, sha256=digest, excerpt="\n".join(quotes),
                          reason="已由官方原文核实：" + NOTES.get(q, "税务总局专项附加扣除条款。"))
    if set(records) != set(NOTES) | {f"W0{i}" for i in range(18, 24)}:
        raise ValueError("核验题号不完整")
    return rows, records


def encode(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--copy", action="store_true", help="另建副本，不覆盖已有文件")
    args = parser.parse_args()
    rows, records = recovery()
    preview = []
    for q in sorted(records):
        row, item = rows[q], records[q]
        title = TITLES.get(q, row["official_source_title"])
        preview.append(dict(question_id=q, old_url=row["official_source_url"], new_url=item["url"],
                            old_title=row["official_source_title"], new_title=title,
                            needs_human_double_check=row["needs_human_double_check"],
                            verification=item["reason"], source_sha256=item["sha256"],
                            evidence="manual_6_official_recovery.md " + q))
        row.update(official_source_url=item["url"], official_source_title=title)
    text = encode(preview)
    if args.dry_run:
        print(text.replace("\r\n", "\n"), end="")
        return
    outputs = {"question_bank_patch_preview.csv": text}
    if args.copy:
        outputs["question_bank_100_recovered.csv"] = encode(list(rows.values()))
    for name, content in outputs.items():
        path = HERE / name
        raw = content.encode("utf-8-sig")
        if not path.exists():
            with path.open("xb") as f:
                f.write(raw)
        if path.is_symlink() or path.read_bytes() != raw:
            raise FileExistsError(f"拒绝覆盖：{path}")
        print(path, len(raw), hashlib.sha256(raw).hexdigest(), content.splitlines()[0])


if __name__ == "__main__":
    main()

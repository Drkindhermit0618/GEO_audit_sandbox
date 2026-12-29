"""填完全部决定后运行；--dry-run 校验当前表并在内存模拟三种决定。"""
import argparse
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / "pilot/domain_map.csv"
SOURCE = HERE.parent / "domain_expansion/domain_tier_candidates_v2.csv"
PACK = HERE / "review_120_domains_pack.csv"
OUTPUT = HERE / "domain_tier_table_v2_approved.csv"
FIELDS = "domain org_name suggested_tier domain_category basis_under_tcapt026 verification_note".split()
TIERS = {"A", "B", "C", "D"}


def read(path, digest=None):
    if digest and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"源文件版本变化：{path}")
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        data = list(reader)
        if path == PACK and reader.fieldnames != FIELDS + ["human_decision", "final_tier"]:
            raise ValueError("审核表表头已改变")
        if any(None in row or None in row.values() for row in data):
            raise ValueError(f"列数异常：{path}")
        return data


def merge(base, source, pack, partial=False):
    by_name = {r["domain"]: r for r in source}
    if len(base) != 218 or len(pack) != 120 or len(by_name) != 120:
        raise ValueError("表规模异常")
    result = list(base)
    pending = 0
    for row in pack:
        name = row["domain"]
        ref = by_name.pop(name, None)
        if not ref or any(ref[k] != row[k] for k in FIELDS):
            raise ValueError(f"{name}: 重复、未知或原字段被修改")
        decision = row["human_decision"].strip().lower()
        tier = row["final_tier"].strip().upper()
        if not decision and partial and (not tier or tier in TIERS):
            pending += 1
            continue
        if decision == "reject" and not tier:
            continue
        if decision == "approve" and tier in ("", ref["suggested_tier"]):
            tier = ref["suggested_tier"]
        elif decision != "edit" or tier not in TIERS:
            raise ValueError(f"{name}: approve 沿用建议，edit 必填 A/B/C/D，reject 留空等级；正式运行不能漏审")
        result.append(dict(zip(base[0], [
            name, ref["org_name"], tier, ref["basis_under_tcapt026"],
            ref["domain_category"] + "；原建议 " + ref["suggested_tier"] + "；" + ref["verification_note"],
            "v2 人工决定：" + decision])))
    return result, pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    base = read(BASE, "530685cc9ad472e047c350fd7cd8249acca993196cb63c0af2cf67103f447503")
    source = read(SOURCE, "1c2444d910bfc9c8cc029a8e8acb756e947f3b1c346f6ecbf143b3a651d10b98")
    pack = read(PACK)
    result, pending = merge(base, source, pack, args.dry_run)
    if args.dry_run:
        mock = [dict(r, human_decision="reject", final_tier="") for r in pack]
        mock[0]["human_decision"] = "approve"
        new = "B" if mock[1]["suggested_tier"] == "A" else "A"
        mock[1].update(human_decision="edit", final_tier=new)
        test, _ = merge(base, source, mock)
        if (test[:218] != base or len(test) != 220 or
                [r["主域名"] for r in test[218:]] != [r["domain"] for r in mock[:2]] or
                [r["域名级等级"] for r in test[218:]] != [mock[0]["suggested_tier"], new]):
            raise RuntimeError("模拟合并失败")
        print(f"PASS dry-run: 218 + {len(result)-218}; pending={pending}; approve/edit/reject OK; no write")
        return
    with OUTPUT.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(base[0]))
        writer.writeheader()
        writer.writerows(result)
    if read(OUTPUT) != result:
        raise RuntimeError("输出回读不一致")
    print(OUTPUT, len(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error) as exc:
        raise SystemExit(str(exc))

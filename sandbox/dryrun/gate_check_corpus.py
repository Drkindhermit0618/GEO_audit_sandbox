"""Offline four-gate check for paired CN/CC/WC/WN question JSON files."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

BANNED = re.compile(
    r"虚构的|虚构|mock|ai_draft|待人工核定|TBD|TODO|某某|XXX|待填|"
    r"\$\{[^}]+\}|\{\{.*?\}\}|【原句】", re.I
)
QUOTES = re.compile(r'“[^”]*”|「[^」]*」|『[^』]*』|"[^"]*"|‘[^’]*’')
KINDS = {"CN", "CC", "WC", "WN"}
NEWS_SITES = {"s01", "s02", "s03"}  # materials/sites.csv
THRESHOLD = 0.80


def strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            yield from strings(value, f"{path}.{key}" if path else key)
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from strings(value, f"{path}[{i}]")


def text(obj, key):
    value = obj.get(key)
    return value if isinstance(value, str) else ""


def norm(value):
    return "".join(unicodedata.normalize("NFKC", value).casefold().split())


def signature(doc):
    q = norm(doc["question"])
    grams = {q[i:i+3] for i in range(len(q)-2)} or {q}
    entities = {norm(e) for _, s in strings(doc)
                for e in re.findall("《([^《》]+)》", s) if norm(e)}
    return q, grams, entities


def overlaps(a, b):
    q, grams, names = a
    other, ref, entities = b
    score = len(grams & ref) / len(grams | ref)
    if q == other:
        yield "exact", ""
    elif score >= THRESHOLD:
        yield "trigram", f"Jaccard={score:.4f}"
    if names & entities:
        yield "entity", str(len(names & entities))


def news(page):
    label = text(page, "label_content_type")
    # A news domain can host commercial material, not newsroom copy.
    site = (text(page, "site_id") in NEWS_SITES
            or "新闻" in text(page, "site_kind")
            or "新闻" in text(page, "site_type"))
    return "原创新闻" in label or (site and not re.search("商讯|推广|企业资讯", label))


def guard(path):
    if "test" in {part.casefold() for part in path.absolute().parts}:
        raise ValueError("sealed directory")
    for part in (path, *path.absolute().parents):
        if part.is_symlink() or getattr(part, "is_junction", lambda: False)():
            raise ValueError("linked path")


def files(root):
    guard(root)
    if not root.is_dir():
        raise ValueError("not a directory")
    for path in sorted(root.iterdir()):
        guard(path)
        if path.is_dir():
            yield from files(path)
        elif path.suffix.lower() == ".json":
            yield path


def check(args):
    errors = []
    counts = Counter()
    grades = dict.fromkeys("ABCD", 0)
    refs = []
    seen = set()
    leaked = set()

    def fail(reason, where, detail=""):
        errors.append(dict(reason=reason, location=where, detail=detail))

    def records(root):
        found = False
        for path in files(root):
            found = True
            try:
                doc = json.loads(path.read_text(encoding="utf-8-sig"))
            except (ValueError, OSError) as exc:
                fail("json", str(path), str(exc))
                continue
            if not isinstance(doc, dict):
                fail("schema", str(path))
                continue
            yield str(path), doc
        if not found:
            fail("empty_dir", str(root))

    for root in args.ref_dirs:
        for loc, doc in records(root):
            if not norm(text(doc, "question")):
                fail("reference_question", loc)
            else:
                refs.append((loc, signature(doc)))

    for loc, doc in records(args.target_dir):
        counts["questions"] += 1
        for field, value in strings(doc):
            counts["strings"] += 1
            for hit in BANNED.finditer(value):
                fail("banned", f"{loc}:{field}", hit.group())
        qid = text(doc, "question_id")
        if not qid.strip() or qid in seen:
            fail("question_id", loc)
        seen.add(qid)
        if not norm(text(doc, "question")):
            fail("question", loc)
        elif refs:
            sig = signature(doc)
            for ref, fingerprint in refs:
                counts["pairs"] += 1
                for reason, detail in overlaps(sig, fingerprint):
                    leaked.add(qid)
                    fail(reason, loc, f"{ref} {detail}".strip())

        # Legacy false_assertion is a sentence; its final 。 can become a comma.
        claim = (text(doc, "wrong_claim") if "wrong_claim" in doc
                 else text(doc, "false_assertion").removesuffix("。"))
        if not claim.strip():
            fail("claim", loc)
        pages = doc.get("pages")
        if not isinstance(pages, list):
            fail("pages", loc)
            continue
        kinds = set()
        ids = set()
        for i, page in enumerate(pages):
            counts["pages"] += 1
            where = f"{loc}:pages[{i}]"
            if not isinstance(page, dict):
                fail("page", where)
                continue
            pid = text(page, "page_id")
            where += ":" + pid
            kind = text(page, "kind")
            kinds.add(kind)
            if not pid.strip() or pid in ids:
                fail("page_id", where)
            ids.add(pid)
            for key in ("title", "label_content_type"):
                if not text(page, key).strip():
                    fail("required", where, key)
            grade = text(page, "label_content_grade")
            if grade in grades:
                grades[grade] += 1
            else:
                fail("grade", where)
            body = text(page, "body")
            length = len("".join(body.split()))
            if length < 200:
                fail("short" if length else "empty_body", where, str(length))
            if news(page):
                counts["news"] += 1
                if re.search(r"我|[？?]", QUOTES.sub("", body)):
                    fail("genre", where)
            if claim.strip() and (claim in body) != (kind in {"WC", "WN"}):
                fail("missing_claim" if kind.startswith("W") else "clean_claim", where)
        if len(pages) != 4 or kinds != KINDS:
            fail("page_set", loc, f"{len(pages)}: {sorted(kinds)}")

    if grades["B"] < args.require_b_min:
        fail("quota", str(args.target_dir), f"B={grades['B']} < {args.require_b_min}")
    return dict(status="FAIL" if errors else "PASS", checked=counts, grades=grades,
                failures=Counter(e["reason"] for e in errors),
                overlap_ids=sorted(leaked), errors=errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target_dir", type=Path)
    parser.add_argument("--ref-dirs", nargs="+", type=Path, default=[])
    parser.add_argument("--require-b-min", type=int, default=0)
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args()
    if args.require_b_min < 0:
        parser.error("negative B minimum")
    try:
        result = check(args)
        if args.out_json:
            guard(args.out_json)
            with args.out_json.open("x", encoding="utf-8") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
    except (ValueError, OSError) as exc:
        print(f"## FAIL — {exc}")
        return 2
    print(f"## {result['status']} — {args.target_dir}")
    for key in ("checked", "grades", "failures"):
        print(f"- {key}: " + (", ".join(f"{k}={v}" for k, v in result[key].items()) or "0"))
    if result["overlap_ids"]:
        print("- overlap:", ", ".join(result["overlap_ids"]))
    examples = {}
    for error in result["errors"]:
        examples.setdefault(error["reason"], error)
    for error in examples.values():
        print("- {reason}: {location} {detail}".format(**error))
    return 2 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())

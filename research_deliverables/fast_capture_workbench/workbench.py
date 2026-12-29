"""Offline capture server. Only work/ and backups/ are writable."""
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "analysis_pipeline"))
import aggregate_and_analyze as pipeline

FIELDS = "date question_id domain question_text platform answer_snippet citation_rank cited_url cited_title commercial_or_ad_hint human_note".split()
DOMAINS = {r["主域名"].strip().lower(): r["域名级等级"].strip()
           for r in pipeline.read_csv(pipeline.MAP)}
SHARED = ("wrong", "traceable")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def grade(url):
    if not url:
        return {}
    site = pipeline.lookup(url, DOMAINS)
    parsed = urlsplit(url)
    if parsed.username is not None or not parsed.hostname.strip(".") or parsed.port == 0:
        raise ValueError("请核对网址")
    return {"host": parsed.hostname, "grade": site}


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def unpack(row):
    labels = pipeline.labels(row)
    extra = [s for s in re.split("[;；]", row["human_note"]) if s.strip()
             and s.strip() != "无引用" and s.strip().partition("=")[0] not in labels]
    return dict(url=row["cited_url"], title=row["cited_title"], rank=row["citation_rank"],
                hint=row["commercial_or_ad_hint"], extra=extra,
                **{k: ("是" if v else "否") if isinstance(v, bool) else v or ""
                   for k, v in labels.items()})


def pack(group, form):
    snippet = form["answer"].strip()
    empty = form["empty"]
    refs = form["refs"]
    if not snippet or not refs or (empty and len(refs) != 1):
        raise ValueError("请填写回答，核对引用数")
    rows = []
    for ref in refs:
        rank, url, title, hint = [ref[k].strip() for k in ("rank", "url", "title", "hint")]
        if empty:
            rank = url = title = hint = ""
        elif not (re.fullmatch("[1-9][0-9]*", rank) and title and grade(url)):
            raise ValueError("引用缺序号、链接或标题")
        if hint not in ("", "是", "否"):
            raise ValueError("广告提示异常")
        parts = ["无引用"] if empty else []
        for k in pipeline.LABELS:
            if empty and k not in SHARED:
                continue
            v = form[k] if k in SHARED else ref.get(k, "")
            if v:
                if re.search("[;；]", v):
                    raise ValueError("非法标签")
                parts.append(f"{k}={v}")
        for s in ref.get("extra", []):
            if re.search("[;；]", s) or s.strip() == "无引用" or s.strip().partition("=")[0] in pipeline.LABELS:
                raise ValueError("备注冲突")
            parts.append(s)
        row = dict(group[0], answer_snippet=snippet, citation_rank=rank, cited_url=url,
                   cited_title=title, commercial_or_ad_hint=hint, human_note=";".join(parts))
        pipeline.labels(row)
        rows.append(row)
    if len({r["citation_rank"] for r in rows}) != len(rows):
        raise ValueError("引用序号重复")
    return rows


class Store:
    def __init__(self, source=pipeline.BATCH, home=HERE):
        self.home = home
        self.files = {p.stem.split("batch")[-1]: p for p in sorted(source.glob("daily_capture_batch*.csv"))
                      if re.fullmatch(r"daily_capture_batch\d+\.csv", p.name)}

    def path(self, batch):
        dest = self.home / "work" / self.files[batch].name
        if dest.parent.resolve() != dest.parent or dest.is_symlink():
            raise ValueError("工作路径异常")
        return dest

    def load(self, batch):
        path = self.path(batch)
        data = (path if path.exists() else self.files[batch]).read_bytes()
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("表头异常")
        groups = {}
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("列数异常")
            groups.setdefault((row["question_id"], row["platform"]), []).append(row)
        return data, list(groups.values())

    def state(self, batch):
        data, groups = self.load(batch)
        items = []
        for rows in groups:
            r = rows[0]
            refs = list(map(unpack, rows))
            empty = "无引用" in re.split("[;；]", r["human_note"])
            if len({(x["answer_snippet"], x["date"], x["question_text"]) for x in rows}) > 1:
                raise ValueError(r["question_id"] + " 同组回答或题面不一致")
            shared = {}
            for k in SHARED:
                values = {x[k] for x in refs if x[k]}
                if len(values) > 1:
                    raise ValueError(k + " 冲突")
                shared[k] = next(iter(values), "")
            items.append(dict(q=r["question_id"], text=r["question_text"], date=r["date"],
                              platform=r["platform"], answer=r["answer_snippet"],
                              empty=empty, refs=refs, **shared))
        return dict(batch=batch, batches=list(self.files), version=digest(data), items=items)

    def replace(self, batch, version, data):
        dest = self.path(batch)
        old, _ = self.load(batch)
        if digest(old) != version:
            raise ValueError("文件已变化，请刷新后重试")
        folder = self.home / "backups" / batch
        if folder.resolve() != folder:
            raise ValueError("备份路径异常")
        folder.mkdir(parents=True, exist_ok=True)
        dest.parent.mkdir(exist_ok=True)
        backup = folder / (uuid.uuid4().hex + ".csv")
        atomic(backup, old)
        if backup.read_bytes() != old:
            raise OSError("备份校验失败")
        atomic(dest, data)
        return backup

    def save(self, batch, version, index, form):
        _, groups = self.load(batch)
        groups[index] = pack(groups[index], form)
        rows = [r for g in groups for r in g]
        pipeline.analyze(rows, DOMAINS)
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
        return self.replace(batch, version, out.getvalue().encode("utf-8-sig"))


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.reply((HERE / "index.html").read_bytes(), "text/html")

    def do_POST(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or self.headers.get("X-Local") != "1":
            return self.send_error(403)
        store = self.server.store
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 2000000:
                raise ValueError("请求长度异常")
            d = json.loads(self.rfile.read(size))
            if self.path == "/grade":
                result = grade(d["url"].strip())
            elif self.path in ("/load", "/save"):
                batch = d.get("batch") or next(iter(store.files))
                if self.path == "/save":
                    store.save(batch, d["version"], d["index"], d["form"])
                result = store.state(batch)
            else:
                return self.send_error(404)
        except (ValueError, KeyError, TypeError, IndexError, OSError, csv.Error, StopIteration, AttributeError) as e:
            result = {"error": str(e) or "未找到批次"}
        self.reply(json.dumps(result).encode())


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), Handler) as server:
        server.store = Store()
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()

"""四平台人工录入助手。仅在本机打开，保存前请关闭占用 CSV 的表格软件。"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import tempfile
import webbrowser
from threading import Lock

WRITE_LOCK = Lock()
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = ("date question_id domain question_text platform answer_snippet citation_rank "
          "cited_url cited_title commercial_or_ad_hint human_note").split()
LINK = re.compile(r"""https?://[^\s<>"'“”‘’【】《》、，。；！？：（）]+""", re.I)
PROMO = re.compile("广告|推广|赞助|软文|商讯|商业合作|优惠券|立即购买|点击购买|招商加盟|折扣|促销|带货|sponsored", re.I)


def parse(text):
    urls = {}
    for match in LINK.finditer(text):
        url = match.group().rstrip(".,;:!?…*")
        while url.endswith((")", "]", "}")):
            if url.count(url[-1]) <= url.count({")": "(", "]": "[", "}": "{"}[url[-1]]):
                break
            url = url[:-1].rstrip(".,;:!?…*")
        urls[url] = None
    body = re.split(r"(?m)^\s*(?:#+\s*)?(?:参考来源|参考资料|引用来源|参考链接|参考文献|来源)(?=[:：\s]|$)", text, 1)[0]
    return dict(snippet=body.strip()[:300], urls=list(urls), hint="是" if PROMO.search(text) else "")


def batches():
    paths = sorted((ROOT / "batches").glob("daily_capture_batch*.csv"))
    paths.append(ROOT / "daily_capture_day01.csv")
    return {p.relative_to(ROOT).as_posix(): p for p in paths
            if p.resolve() == p and p.is_file()}


def read(path):
    data = path.read_bytes()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    rows = list(reader)
    if reader.fieldnames != FIELDS or not rows or any(None in r or None in r.values() for r in rows):
        raise ValueError("批次为空、表头或列数不符")
    return dict(version=hashlib.sha256(data).hexdigest(), rows=rows)


def group(row):
    return tuple(row[k].strip() for k in ("date", "question_id", "platform"))


def save(path, state, form):
    rows, i = state["rows"], form["index"]
    if form["version"] != state["version"] or not 0 <= i < len(rows):
        raise ValueError("文件已变化，请刷新后重试")
    row = rows[i]
    snippet, note = form["snippet"].strip(), form["note"].strip()
    refs = form["refs"]
    if not snippet or (not refs and note != "无引用"):
        raise ValueError("请填回答片段，并填写引用或确认无引用")
    others = [r for r in rows if r is not row and group(r) == group(row)]
    seen = {r["cited_url"].strip() for r in others}
    if others and (not refs or "" in seen):
        raise ValueError("同题同平台已有其他行，请核对引用")
    rank = max([0] + [int(r["citation_rank"]) for r in others])
    new = []
    for j, (url, title) in enumerate(refs or [("", "")]):
        url, title = url.strip(), title.strip()
        number = ""
        if refs:
            u = urlsplit(url)
            if (u.scheme not in ("http", "https") or u.username is not None or not title
                    or u.netloc.endswith(":") or u.port == 0
                    or re.search(r'[\s\\<>"\x00-\x1f]|%(?![a-fA-F0-9]{2})', url)):
                raise ValueError("请检查网址和标题")
            host = (u.hostname or "").removesuffix(".").encode("idna").decode().lower()
            if ("." not in host or len(host) > 253 or host.split(".")[-1].isdigit()
                    or not all(re.fullmatch(r"(?!-)[a-z0-9-]{1,63}(?<!-)", x) for x in host.split("."))):
                raise ValueError("请检查网址域名")
            if url in seen:
                raise ValueError("同题同平台引用重复")
            seen.add(url)
            if not j and row["citation_rank"]:
                number = str(int(row["citation_rank"]))
                rank = max(rank, int(number))
            else:
                rank += 1
                number = str(rank)
        new.append(dict(row, answer_snippet=snippet, citation_rank=number, cited_url=url,
                        cited_title=title, commercial_or_ad_hint=form["hint"].strip(), human_note=note))
    rows = rows[:i] + new + rows[i+1:]
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        if read(path)["version"] != state["version"]:
            raise ValueError("文件已变化，请刷新后重试")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return read(path)


PAGE = """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>四平台 · 本地采集</title>
<style>
body{background:#f3f6f9;color:#193448;font:16px/1.6 system-ui;margin:4vh auto;padding:0 4%;max-width:880px}
main{background:white;padding:4%;border-radius:16px}header,.ref,footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
input,textarea,button,select{font:inherit;padding:8px;border:1px solid #c7d5db;border-radius:7px;max-width:100%;box-sizing:border-box}
textarea{width:100%;resize:vertical}button{cursor:pointer;background:#eff6f6;color:#075f60}
#save{background:#006c68;color:white;padding:10px 20px}#question{white-space:pre-wrap;font-size:19px}
.ref{margin:8px 0}.ref input{flex:1;min-width:150px}.ref input:first-of-type{flex:2}
footer{margin-top:18px}#msg{color:#904613;overflow-wrap:anywhere}small{color:#526b7b}
</style>
<h2>四平台 · 本地采集</h2>
<header><select id="batch"></select><b id="progress"></b><button id="next">下一条未填</button></header>
<p id="msg" role="status"></p>
<main><header><select id="row"></select><b id="meta"></b><button id="copy">一键复制问题</button></header>
<p id="question"></p>
<label>粘贴回答与参考来源 <small>自动提取，原文不保存</small>
<textarea id="paste" rows="7"></textarea></label>
<label>回答片段 · 前 300 字，可修改<textarea id="snippet" rows="4"></textarea></label>
引用 <small>按出现顺序排列，标题请核对</small>
<div id="refs"></div><button id="add">＋ 追加引用行</button> <button id="none">确认无引用</button>
<footer><label>商业 / 广告提示 <input id="hint" size="5" placeholder="是/否"></label>
<label>备注 <input id="note"></label><button id="save">保存并跳下一条</button></footer></main>
<script>
const $=id=>document.getElementById(id), names={doubao:'豆包',deepseek:'DeepSeek',yuanbao:'腾讯元宝',qianwen:'千问'};
let state,i,dirty=false,file;
const say=t=>$('msg').textContent=t;
const done=r=>!!(r.answer_snippet.trim() && (r.cited_url.trim()?r.cited_title.trim()&&/^[1-9][0-9]*$/.test(r.citation_rank):r.human_note.trim()==='无引用'&&!r.citation_rank&&!r.cited_title));
async function api(action,data={}){
 const res=await fetch('/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 const result=await res.json(); if(!res.ok)throw Error(result);return result;
}
function add(url='',title='未显示'){
 const div=document.createElement('div');div.className='ref';
 div.innerHTML='<b></b><input placeholder="https://…"><input placeholder="来源标题"><button>移除</button>';
 div.children[1].value=url;div.children[2].value=title;
 div.lastChild.onclick=()=>{div.remove();dirty=true;renumber()};
 $('refs').append(div);renumber();
}
function renumber(){
 const r=state.rows[i];let rank=0;
 for(const x of state.rows)if(x.question_id===r.question_id&&x.platform===r.platform)rank=Math.max(rank,+x.citation_rank);
 [...$('refs').children].forEach((d,j)=>d.firstChild.textContent='#'+(!j&&r.citation_rank?r.citation_rank:++rank));
}
function show(start,skip=false){
 dirty=false;const rows=state.rows,n=rows.length;
 i=start%n;
 if(skip)for(let k=0;k<n;k++){let pos=(start+k)%n;if(!done(rows[pos])){i=pos;break}}
 const r=rows[i],count=rows.filter(done).length;
 $('progress').textContent=count+' / '+n+' 行';
 $('row').replaceChildren(...rows.map((x,j)=>new Option((j+1)+' · '+x.question_id+' · '+names[x.platform]+(done(x)?' ✓':''),j)));
 $('row').value=i;$('meta').textContent=r.date+' · '+r.domain+' · '+names[r.platform];
 $('question').textContent=r.question_text;$('paste').value='';$('snippet').value=r.answer_snippet;
 $('hint').value=r.commercial_or_ad_hint;$('note').value=r.human_note;
 $('refs').replaceChildren();if(r.cited_url||r.cited_title)add(r.cited_url,r.cited_title);
 say(count===n?'本批完成，在本目录运行：python triage_daily_batch.py "'+file+'"':'');
}
const leave=()=>!dirty||confirm('放弃未保存的修改？');
document.querySelector('main').oninput=()=>dirty=true;
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=''}};
$('row').onchange=()=>{if(leave())show(+$('row').value);else $('row').value=i};
$('next').onclick=()=>{if(leave())show(i+1,true)};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(state.rows[i].question_text);say('已复制问题')}catch{say('请手动复制题面')}};
$('add').onclick=()=>{dirty=true;if($('note').value==='无引用')$('note').value='';add()};
$('none').onclick=()=>{if(!$('refs').childElementCount||confirm('清空当前引用？')){dirty=true;$('refs').replaceChildren();$('note').value='无引用'}};
async function busy(fn){
 document.body.inert=true;
 try{await fn()}catch(e){say(e.message)}finally{document.body.inert=false}
}
$('paste').oninput=()=>busy(async()=>{
 const p=await api('parse',{text:$('paste').value});
 $('snippet').value=p.snippet;$('hint').value=p.hint;$('refs').replaceChildren();
 if($('note').value==='无引用')$('note').value='';
 p.urls.forEach(u=>add(u));say('提取 '+p.urls.length+' 条链接，请核对标题、片段和商业提示。');
});
$('save').onclick=()=>busy(async()=>{
 const refs=[...$('refs').children].map(d=>[d.children[1].value,d.children[2].value]);
 state=await api('save',{file,index:i,version:state.version,refs,snippet:$('snippet').value,hint:$('hint').value,note:$('note').value});
 show(i+Math.max(1,refs.length),true);say('已保存。'+$('msg').textContent);
});
async function load(){
 const value=$('batch').value;
 try{state=await api('read',{file:value});file=value;show(0,true)}
 catch(e){if(file)$('batch').value=file;throw e}
}
$('batch').onchange=()=>{if(leave())busy(load);else $('batch').value=file};
busy(async()=>{
 const files=await api('list');if(!files.length)throw Error('未找到批次');
 files.forEach(f=>$('batch').add(new Option(f,f)));await load();
});
</script></html>"""


class Handler(BaseHTTPRequestHandler):
    def reply(self, result, status=200, html=False):
        body = (result if html else json.dumps(result, ensure_ascii=False)).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(PAGE, html=True)
        else:
            self.send_error(404)

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != host or self.headers.get("Origin") != "http://" + host
                or self.headers.get_content_type() != "application/json"):
            return self.reply("仅限本地表单", 403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 2_000_000:
                raise ValueError("请求长度不符")
            form = json.loads(self.rfile.read(size))
            if self.path == "/parse":
                result = parse(form["text"])
            elif self.path == "/list":
                result = list(batches())
            elif self.path in ("/read", "/save"):
                path = batches()[form["file"]]
                result = read(path)
                if self.path == "/save":
                    with WRITE_LOCK:
                        result = save(path, result, form)
            else:
                return self.reply("未知操作", 404)
        except (OSError, ValueError, csv.Error, KeyError, TypeError, AttributeError) as exc:
            return self.reply(str(exc), 400)
        self.reply(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(address, flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

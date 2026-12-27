"""Offline citation diagnostics. Python 3.10+."""
import sys
sys.dont_write_bytecode = True
import guard
import argparse
import csv
import html
import io
import itertools
import json
import math
import os
import re
import tempfile
from fractions import Fraction
from urllib.parse import urlsplit

PLAT = ("豆包","DeepSeek","腾讯元宝","通义千问")
G = "ABCD"
FIELDS = "citation_id platform domain domain_grade content_grade citation_exists visible_adoption".split()
MODES = ("SYNTHETIC","REAL")
LABEL = dict(mismatch="总体评级错配", high_low="高挂低质", low_high="低挂高质",
             ghost="幽灵引用", formal="形式引用未采纳")
NAMES = ["mismatch_"+s for s in ("summary.json","tables.md","tables.tex","report.html","manifest.json")]
MAN = NAMES[-1]
NOTE = "信源 A/B/C/D 分级体系源自团体标准 T/CAPT 026—2026，非本团队自创。"
SUFFIX = set("com.cn net.cn org.cn gov.cn edu.cn ac.cn mil.cn co.uk org.uk ac.uk gov.uk com.au com.hk com.tw co.jp co.kr co.in com.br com.sg".split())
CONFIG = dict(schema="domain_mismatch_kit/1", alpha=.05, z=1.959963984540054,
              suffixes=sorted(SUFFIX), platforms=PLAT, unit="citation", family=6)

def require(ok, message="invalid data"):
    if not ok:
        raise ValueError(message)

def domain(raw):
    require(not any(c.isspace() for c in raw) and "\\" not in raw)
    u = urlsplit(raw if "://" in raw or raw.startswith("//") else "//"+raw)
    require(u.scheme in ("","http","https") and u.hostname and u.username is None)
    require(u.port is None or u.port > 0)
    name = u.hostname.removesuffix(".").encode("idna").decode().lower()
    parts = name.split(".")
    require(len(name)<=253 and len(parts)>=2 and not parts[-1].isdigit())
    require(all(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in parts))
    n = 3 if ".".join(parts[-2:]) in SUFFIX else 2
    require(len(parts)>=n)
    return ".".join(parts[-n:])

def unique(pairs):
    d = dict(pairs)
    require(len(d)==len(pairs))
    return d

def parse(data, ext, mode=None):
    stream = io.StringIO(data.decode("utf-8-sig"), newline="")
    if ext == ".csv":
        rows = csv.DictReader(stream,strict=True)
        require(rows.fieldnames and len(set(rows.fieldnames))==len(rows.fieldnames))
    else:
        require(ext==".jsonl")
        rows = (json.loads(x,object_pairs_hook=unique) for x in stream)
    seen, result, modes = set(), [], set()
    for i,r in enumerate(rows,1):
        try:
            require(isinstance(r,dict) and None not in r)
            cid,p,d,a,b,e,v = [r[k] for k in FIELDS]
            require(isinstance(cid,str) and cid.strip() and cid.strip() not in seen)
            seen.add(cid.strip())
            m = r.get("dataset_mode",mode)
            require(m in MODES and mode in (None,m))
            modes.add(m)
            require(len(modes)==1 and p in PLAT and isinstance(d,str))
            require(a in tuple(G) and b in tuple(G+"U"))
            require(all(type(x) in (str,int) and str(x) in ("0","1","U") for x in (e,v)))
            require((str(e),str(v))!=("0","1"))
            result.append((p,domain(d),a,b,str(e),str(v)))
        except (ValueError,KeyError,TypeError,UnicodeError):
            raise ValueError(f"invalid row {i}") from None
    require(result,"empty input")
    return result,modes.pop()

def wilson(k,n):
    if not n:
        return [None,None]
    z = CONFIG["z"]
    mid = k+z*z/2
    delta = z*math.sqrt(k*(1-k/n)+z*z/4)
    return [0 if not k else (mid-delta)/(n+z*z),1 if k==n else (mid+delta)/(n+z*z)]

def point(k,n):
    return dict(k=k,n=n,rate=k/n if n else None,wilson95=wilson(k,n))

def summarize(rows):
    matrix = {a:dict.fromkeys(G+"U",0) for a in G}
    for _,_,a,b,e,v in rows:
        matrix[a][b]+=1
    n = len(rows)
    unknown = sum(m["U"] for m in matrix.values())
    metrics = {}
    def add(key,k,u,possible):
        metrics[key] = dict(known=point(k,n-u),unknown=u,optimistic=point(k,n),
                            pessimistic=point(k+possible,n))
    add("mismatch",n-unknown-sum(matrix[a][a] for a in G),unknown,unknown)
    for key,x,y in [("high_low","AB","CD"),("low_high","CD","AB")]:
        add(key,sum(matrix[a][b] for a in x for b in y),unknown,sum(matrix[a]["U"] for a in x))
    ghost = sum(e=="U" for *_,e,v in rows)
    add("ghost",sum(e=="0" for *_,e,v in rows),ghost,ghost)
    u = sum(e!="0" and v!="1" and "U" in (e,v) for *_,e,v in rows)
    add("formal",sum(e=="1" and v=="0" for *_,e,v in rows),u,u)
    return dict(n=n,matrix=matrix,metrics=metrics)

def fisher(a,b,c,d):
    # Fixed margins: compare integer masses before dividing, including ties.
    m,n,k = a+b,c+d,a+c
    def mass(x):
        return math.comb(m,x)*math.comb(n,k-x)
    obs = mass(a)
    return Fraction(sum(t for x in range(max(0,k-n),min(m,k)+1)
                        if (t:=mass(x))<=obs),math.comb(m+n,k))

def holm(ps):
    out = [None]*len(ps)
    last = 0
    for j,i in enumerate(sorted(range(len(ps)),key=ps.__getitem__)):
        last = min(1,max(last,(len(ps)-j)*ps[i]))
        out[i] = last
    return out

def analyze(rows,mode):
    groups = {"全量":summarize(rows)}
    for p in PLAT:
        groups[p]=summarize([r for r in rows if r[0]==p])
    tests=[]
    for key in ("high_low","ghost"):
        pairs=list(itertools.combinations(PLAT,2))
        ps=[]
        for x,y in pairs:
            a,b=[groups[p]["metrics"][key]["known"] for p in (x,y)]
            ps.append(fisher(a["k"],a["n"]-a["k"],b["k"],b["n"]-b["k"]) if a["n"]*b["n"] else None)
        adjusted=holm([1 if p is None else p for p in ps])
        for pair,p,q in zip(pairs,ps,adjusted):
            tests.append(dict(metric=key,pair=pair,p=float(p) if p is not None else None,
                              holm=float(q) if p is not None else None,
                              significant=p is not None and q<=Fraction(1,20)))
    ranks={}
    for p,d,a,b,*_ in rows:
        if d not in ranks:
            ranks[d]=dict(domain=d,total=0,count=0,platforms=dict.fromkeys(PLAT,0))
        r=ranks[d]
        r["total"]+=1
        r["count"]+=int(a in "AB" and b in "CD")
        r["platforms"][p]+=1
        r["rate"]=r["count"]/r["total"]
    return dict(dataset_mode=mode,config=CONFIG,groups=groups,tests=tests,
                domains=sorted(ranks.values(),key=lambda r:(-r["count"],-r["rate"],r["domain"])))

def tex(s):
    return re.sub(r"([%&_#$\{\}])",r"\\\1",str(s))

def fmt(x):
    return "NA" if x is None else f"{x:.6g}"

def tables(s):
    for name,g in s["groups"].items():
        yield name+" · 站点 × 内容",["评级",*G,"U"],[[a,*m.values()] for a,m in g["matrix"].items()]
        data=[]
        for key,m in g["metrics"].items():
            k=m["known"]
            data.append([LABEL[key],f'{k["k"]}/{k["n"]}',fmt(k["rate"]),
                         " – ".join(map(fmt,k["wilson95"])),fmt(m["optimistic"]["rate"]),fmt(m["pessimistic"]["rate"])])
        yield name+" · 引用级比例",["指标","事件/有效","比例","Wilson 95%","乐观","悲观"],data
    yield "双侧 Fisher · 每指标六对 Holm",["指标","平台一","平台二","p","Holm p","显著"],[
        [LABEL[t["metric"]],*t["pair"],fmt(t["p"]),fmt(t["holm"]),"是" if t["significant"] else "否"] for t in s["tests"]]
    yield "漂移域名 · 平台列为引用数",["域名","引用","高挂低质","占比",*PLAT],[
        [r["domain"],r["total"],r["count"],fmt(r["rate"]),*r["platforms"].values()] for r in s["domains"]]

def render(s):
    mode=s["dataset_mode"]
    title=mode+" | 四平台引用评级漂移"
    note=NOTE+" 引用不等于采纳。比例按引用计，非按题推断；NA 表示无有效分母。"
    md=["# "+title,note]
    lt=[tex(title)+r"\par",tex(note)+r"\par"]
    web=["""<!doctype html><html lang="zh"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>引用评级漂移</title><style>
body{margin:auto;max-width:1050px;padding:2rem;color:#143445;font:16px system-ui}
h1{background:#093f55;color:white;padding:1rem;border-left:12px solid #fbb440}
table{width:100%;border-collapse:collapse}td,th{text-align:right;padding:.5rem;border-bottom:1px solid #bed5de}
td:first-child,th:first-child{text-align:left}tr:nth-child(even){background:#edf6f7}
@media print{body{padding:0;font-size:9pt}h1{color:black;background:white}tr,h2{break-inside:avoid}h2{break-after:avoid}}
</style><body>""",f"<h1>{title}</h1><p>{note}</p>"]
    for name,head,rows in tables(s):
        md.extend(["","## "+name,""])
        lt.extend([r"\par "+tex(name)+r"\par",r"\begin{tabular}{l"+"r"*(len(head)-1)+"}",r"\toprule"])
        web.append(f"<h2>{name}</h2><table>")
        for i,row in enumerate([head,*rows]):
            md.append("| "+" | ".join(map(str,row))+" |")
            lt.append(" & ".join(map(tex,row))+r" \\")
            tag="th" if not i else "td"
            web.append("<tr>"+"".join(f"<{tag}>{html.escape(str(x))}</{tag}>" for x in row)+"</tr>")
            if not i:
                md.append("|"+"---|"*len(row))
                lt.append(r"\midrule")
        lt.extend([r"\bottomrule",r"\end{tabular}"])
        web.append("</table>")
    web.append("</body></html>")
    return [("\n".join(lines)+"\n").encode() for lines in (md,lt,web)]

def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def info(data):
    return dict(bytes=len(data),sha256=guard.sha(data))

def bundle(data,summary):
    files=dict(zip(NAMES,[encode(summary),*render(summary)]))
    index={name:info(raw) for name,raw in files.items()}
    index[MAN]=dict(bytes=0,sha256="0"*64)
    manifest=dict(tool=CONFIG["schema"],dataset_mode=summary["dataset_mode"],input=info(data),
                  config_sha256=guard.sha(encode(CONFIG)),outputs=index,
                  self_hash="canonical JSON with manifest sha256 set to 64 zeros")
    while index[MAN]["bytes"]!=len(encode(manifest)):
        index[MAN]["bytes"]=len(encode(manifest))
    index[MAN]["sha256"]=guard.sha(encode(manifest))
    files[MAN]=encode(manifest)
    return files

def output(path,create=False):
    p=guard.check(path,directory=True,missing=create)
    repo=guard.PARENT.parent.parent
    guard_root=guard.ROOT
    require(not p.is_relative_to(repo) or (p!=guard_root and p.is_relative_to(guard_root)),
            "output must be inside kit or outside repository")
    if create:
        p.mkdir(parents=True,exist_ok=True)
    return p

def inventory(p):
    raw=guard.check(p/MAN).read_bytes()
    m=json.loads(raw,object_pairs_hook=unique)
    require(raw==encode(m) and m["tool"]==CONFIG["schema"] and m["dataset_mode"] in MODES)
    require(m["config_sha256"]==guard.sha(encode(CONFIG)))
    idx=m["outputs"]
    require(set(idx)==set(NAMES))
    for item in [*idx.values(),m["input"]]:
        require(set(item)=={"bytes","sha256"} and type(item["bytes"]) is int and item["bytes"]>0
                and re.fullmatch("[0-9a-f]{64}",item["sha256"]))
    given=idx[MAN]["sha256"]
    idx[MAN]["sha256"]="0"*64
    require(idx[MAN]["bytes"]==len(raw) and given==guard.sha(encode(m)),"invalid manifest")
    idx[MAN]=info(raw)
    return idx

def inspect(p):
    idx=inventory(p)
    require({f.name for f in p.iterdir()}==set(NAMES),"unexpected or missing file")
    for name in NAMES:
        require(info(guard.check(p/name).read_bytes())==idx[name],"modified artifact")

def build(p,files,force=False):
    existing=any(p.iterdir())
    if existing:
        require(force,"nonempty output: use --force after checking manifest")
        inspect(p)
    with tempfile.TemporaryDirectory(dir=p,prefix=".stage-") as t:
        for name,raw in files.items():
            (guard.Path(t)/name).write_bytes(raw)
        for name in NAMES:
            src=guard.Path(t)/name
            if existing:
                os.replace(src,p/name)
            else:
                with (p/name).open("xb") as dest:
                    dest.write(src.read_bytes())

def verify(p,data,ext,mode):
    inspect(p)
    with tempfile.TemporaryDirectory(dir=guard.ROOT,prefix=".verify-") as tmp:
        rebuilt=guard.Path(tmp)
        build(rebuilt,bundle(data,analyze(*parse(data,ext,mode))))
        for name in NAMES:
            a=guard.check(p/name).read_bytes()
            b=(rebuilt/name).read_bytes()
            require(info(a)==info(b) and a==b,"rebuild mismatch")
            print(name,guard.sha(a),len(a))

def cli():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest="cmd",required=True)
    for name in ("analyze","build","verify"):
        c=sub.add_parser(name)
        c.add_argument("--input","-i",required=True)
        c.add_argument("--mode",choices=MODES)
        if name!="analyze":
            c.add_argument("--out","--output","--out-dir","-o",required=True)
        if name=="build":
            c.add_argument("--force",action="store_true")
    args=parser.parse_args()
    f=guard.check(args.input)
    data=f.read_bytes()
    ext=f.suffix.lower()
    if args.cmd=="verify":
        verify(output(args.out),data,ext,args.mode)
    else:
        s=analyze(*parse(data,ext,args.mode))
        if args.cmd=="analyze":
            sys.stdout.buffer.write(encode(s))
        else:
            p=output(args.out,True)
            require(f.parent!=p)
            build(p,bundle(data,s),args.force)
            print(s["dataset_mode"],"built",len(NAMES))

def run(action):
    try:
        action()
    except (OSError,ValueError,TypeError,KeyError,IndexError,csv.Error,OverflowError,RecursionError) as e:
        print("拒绝操作:",type(e).__name__,str(e) if type(e) is ValueError else "",file=sys.stderr)
        return 2
    finally:
        print(f"socket_events={len(guard.events)} api_calls={len(guard.api_events)} 费用=¥0.00",file=sys.stderr)
    return 0

if __name__=="__main__":
    sys.exit(run(cli))

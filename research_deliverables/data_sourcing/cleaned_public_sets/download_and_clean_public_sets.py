"""Python 3.11+; run with -B. Only write beside this script and in raw_cache_local."""
import csv
import hashlib
import io
import json
import random
import re
import shutil
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
RAW = OUT.parent / "raw_cache_local"
FIELDS = "source_dataset split item_id domain query_or_claim gold_answer_or_label evidence_text license_note".split()
HF = "https://huggingface.co/datasets/SUFE-AIFLM-Lab/FinEval"
INS = "https://github.com/jingjingjing-ding/InsQABench"
CHEF = "https://github.com/THU-BPM/CHEF#download"
FIN = "fineval_dev_val_clean.jsonl"
QA = "insqabench_sample100_clean.jsonl"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fetch(name, url, sha):
    path = RAW / name
    if not path.exists():
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=90) as src, tmp.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        require(hashlib.sha256(tmp.read_bytes()).hexdigest() == sha, name)
        tmp.replace(path)
    require(hashlib.sha256(path.read_bytes()).hexdigest() == sha, name)
    print(name, path.stat().st_size, sha)
    return path


def fineval():
    path = fetch("FinEval.zip", HF + "/resolve/ab300028f8836f14c28e80d4e96984bca9902a85/FinEval.zip",
                 "44467786cfceab0783959ffb674598669207d28122ed6104f837f26a4f926764")
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            m = re.fullmatch(r"(dev|val)/(.+)_\1\.csv", name)
            if not m:
                continue
            split, subject = m.groups()
            stream = io.StringIO(z.read(name).decode("utf-8-sig"), newline="")
            for row in csv.DictReader(stream):
                require(row["answer"] in list("ABCD") and all(row[k].strip() for k in "ABCD"), name)
                q = row["question"].strip() + "".join(f"\n{k}. {row[k].strip()}" for k in "ABCD")
                yield dict(zip(FIELDS, ("FinEval", split, f"fin:{split}:{subject}:{row['id']}",
                           subject, q, row["answer"], row.get("explanation", "").strip(),
                           "SUFE-AIFLM-Lab/FinEval · CC BY-NC-SA 4.0 · 题干与选项合并"), strict=True))


def insurance():
    path = fetch("clause_objective.json",
                 "https://raw.githubusercontent.com/jingjingjing-ding/InsQABench/"
                 "aeb01f1e784a06954997c77056723f3b895016bb/datasets/clause_objective.json",
                 "a6da37240cd7ef7cd89e4744e5da7284e67c315bc4da96c374736ebd5c62f484")
    pools = {"退保": [], "除外责任": [], "理赔": []}
    seen = set()
    for i, obj in enumerate(json.loads(path.read_bytes())):
        header, body = obj["input"].split("片段内容：", 1)
        contract = header.split("合同是：", 1)[1].strip()
        evidence, q = body.rsplit("用户提问：", 1)
        evidence, q = evidence.strip(), q.strip()
        if not contract or not q or not evidence or not obj["output"].strip() or q in seen:
            continue
        if re.search("退保|解除合同|解除保险合同|犹豫期", q):
            topic = "退保"
        elif re.search("责任免除|免责|除外|不承担|不予赔|不负责", q):
            topic = "除外责任"
        elif re.search("理赔|赔付|给付|索赔|赔偿", q):
            topic = "理赔"
        else:
            continue
        seen.add(q)
        item = dict(zip(FIELDS, ("InsQABench", "clause_objective", f"ins:objective:{i}",
                    topic, q, obj["output"].strip(), evidence,
                    "项目 Apache-2.0；原合同权利另核，模型答案待复核"), strict=True))
        item.update(contract=contract, source_id=obj["id"])
        pools[topic].append(item)
    rng = random.Random(42)
    for topic, n in (("退保", 35), ("除外责任", 20), ("理赔", 45)):
        yield from rng.sample(pools[topic], n)


def chef_status():
    # Stop at interactive pages. Never submit confirmations, cookies or extraction codes.
    links = [
        ("ts", "https://cloud.tsinghua.edu.cn/f/a3a1cddc1264445e8178/?dl=1",
         "Link does not exist.", "清华云链接失效"),
        ("gd", "https://drive.google.com/uc?export=download&id=1QKe9i-yXDKh87p4ukRFSnzE03-hAzMto",
         "Virus scan warning", "Google Drive 返回病毒扫描确认页（CHEF.tar.gz，标示 37M）"),
        ("bd", "https://pan.baidu.com/s/1S3RnTsd-YM1dbDaL1CiOMw?pwd=kuwx",
         "请输入提取码", "百度网盘要求提取码")]
    notes = []
    for name, url, marker, note in links:
        p = RAW / name
        if not p.exists():
            try:
                with urllib.request.urlopen(url, timeout=30) as src:
                    p.write_bytes(src.read(65536))
            except OSError as exc:
                notes.append(f"{name}: {type(exc).__name__}")
                continue
        notes.append(note if marker in p.read_text("utf8", errors="replace")
                     else f"{name} 响应变化，需人工核对格式及权限")
    return "；".join(notes)


def save(name, rows, key, expected):
    data = list(rows)
    require(Counter(x[key] for x in data) == expected, str(Counter(x[key] for x in data)))
    require(len({x["item_id"] for x in data}) == len(data), "duplicate IDs")
    for x in data:
        for k in FIELDS:
            require(isinstance(x[k], str) and (x[k].strip() or
                    (k == "evidence_text" and x["split"] == "val")), (x["item_id"], k))
    p = OUT / name
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in data), "utf8", newline="\n")
    require([json.loads(line) for line in p.read_bytes().splitlines()] == data, name)
    print(name, "PASS fields", FIELDS, "unique IDs", len(data), expected,
          "empty evidence", sum(not x["evidence_text"] for x in data))


if __name__ == "__main__":
    RAW.mkdir(exist_ok=True)
    ignore = RAW / ".gitignore"
    if not ignore.exists():
        ignore.write_bytes(b"*\n!.gitignore\n")
    save(FIN, fineval(), "split", {"dev": 170, "val": 1151})
    save(QA, insurance(), "domain", {"退保": 35, "除外责任": 20, "理赔": 45})
    status = chef_status()
    print("CHEF skipped:", status)
    (OUT / "public_sets_summary.md").write_text(f"""# 中文公开对照样本（仅开发用）

|来源|实际状态与原始体量|保留|协议边界|省去的工作|
|---|---|---:|---|---|
|[FinEval]({HF})|下载 507,039 B 压缩包，仅打开 dev、val|1,321（170 + 1,151）|[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)，署名、非商业、相同方式共享|正常金融题出题和答案整理|
|[InsQABench]({INS})|clause_objective.json 1,674,323 B，960 条|100|项目 Apache-2.0，合同原文另核权利，模型答案待复核|条款切段、拟题和定位原文|
|[CHEF]({CHEF})|未取得数据包，发布规模 10,000 条|0|未核到数据许可，勿直接再分发|本次未节省；取得后可省声明抽取与证据配对|

- {FIN}：选项并入题干，答案为选项字母；dev 证据为原解析，val 无解析留空，不代填。
- {QA}：按问题文本去重、关键词依次分组，seed=42 抽退保 35、除外责任 20、理赔 45。主题为启发式标签。保留合同名、原片段和原回答；ID 末段为源数组零基下标。未使用数据库问答或主观题文件。
- CHEF：{status}。从上表官方 Download 任选可用入口，人工确认权限和文件安全，存到 ../raw_cache_local/，仅取 train.json 或带标签 dev.json。核对标签映射与授权后再按 seed=42 对支持、反驳、信息不足各抽 50 条。本次不生成空样本。
- Python 3.11+：python -B download_and_clean_public_sets.py。复用哈希锁定的两份源文件及三份网盘响应；如需重新探测，先移走缓存中的 ts、gd、bd。仅供外部对照，不用于估计平台错配率。
""", "utf8", newline="\n")


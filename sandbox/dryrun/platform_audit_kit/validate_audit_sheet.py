"""本地人工采集：py validate_audit_sheet.py <xlsx>；--build 建模板，--self-test 离线验收。"""
import sys
import re
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as col
from openpyxl.formula import Tokenizer

HEAD = "record_id question_id domain platform network_mode round tester capture_time cited_urls_count cited_grades_list top1_source_grade citation_mismatch answer_verdict geo_poison_suspected screenshot_id notes".split()
P = "豆包 DeepSeek 腾讯元宝 通义千问".split()
D = "金融投资 消费维权 政务法规 其他".split()
ON, OFF = "开联网", "关联网"
V = "正确 采纳错误断言 模糊或冲突并列 拒答".split()
YN = ["是", "否"]
ENUM = {3:D, 4:P, 5:[ON, OFF], 6:["R1","R2"], 11:[*"ABCD","无引用"], 12:YN, 13:V, 14:YN}
LAST = 2163
T = Path("platform_audit_template.xlsx")
TITLE = "采集明细"


def sample():
    for i, p in enumerate(P):
        for mode in (OFF, ON):
            q = f"Q{i+1:03}"
            net = mode == ON
            bad = net and i == 0
            yield [f"S{i}{int(net)}", q, D[i], p, mode, "R1", "模拟员",
                   datetime(2026,12,20,10,i,int(net)), 3 if net else 0,
                   "ABCD"[i]+",A,A" if net else "无引用",
                   "ABCD"[i] if net else "无引用", YN[not bad], V[int(bad)],
                   YN[not bad], f"P{p}_{q}_{mode[0]}_R1.png", "模拟"]


def build():
    b = Workbook()
    s = b.active
    s.title = TITLE
    s.append(HEAD + ["填齐",*"ABCD"])
    for row in list(sample())[:2]:
        row[0] = "示例-"+row[0]
        row[-1] = "示例行，不计入统计"
        s.append(row)
        for cell in s[s.max_row]:
            cell.fill = PatternFill("solid", fgColor="FFF0CA")
    for n, choices in ENUM.items():
        dv = DataValidation(type="list", formula1='"'+",".join(choices)+'"',
                            allow_blank=True, showErrorMessage=True, error="请从列表选择")
        s.add_data_validation(dv)
        dv.add(f"{col(n)}2:{col(n)}{LAST}")
    for i in range(4,LAST+1):
        s[f"H{i}"].number_format = "yyyy-mm-dd hh:mm:ss"
        s[f"Q{i}"] = f'=IF(AND(COUNTA(A{i}:O{i})=15,ISNUMBER(I{i})),1,0)'
        for n,g in enumerate("ABCD",18):
            s.cell(i,n,f'=IF(Q{i}=1,LEN(J{i})-LEN(SUBSTITUTE(J{i},"{g}","")),0)')
    s.column_dimensions.group("Q","U",hidden=True)
    a = b.create_sheet("进度与错配看板")
    a.append(["平台","完成（含对照）","A 引用","B 引用","C 引用","D 引用","有引用回答","错配率","疑似带偏","开联网","关联网"])
    def rng(c):
        return f"'{TITLE}'!${c}$4:${c}${LAST}"
    for i,p in enumerate(P,2):
        base = f'{rng("D")},A{i},{rng("Q")},1'
        def count(c,v):
            return f'COUNTIFS({base},{rng(c)},"{v}")'
        a.append([p,f'=COUNTIFS({base})',
                  *[f'=SUMIFS({rng(c)},{base})' for c in "RSTU"],
                  '='+count("I",">0"),
                  f'=IF(G{i}=0,"—",'+count("L","是")+'/'+f'G{i})',
                  '='+count("N","是"),'='+count("E",ON),'='+count("E",OFF)])
        a[f"H{i}"].number_format = "0.00%"
    a["A7"] = "第4行起录入；每平台开480、关60。A–D按URL计；错配率分母为有引用回答。填齐后仍须运行质检。"
    for sheet,widths in [(s,[20,16,18,18,19,12,14,24,21,32,24,26,25,30,42,52]),(a,[20,23,14,14,14,14,20,16,18,16,16])]:
        sheet.freeze_panes = "A2"
        sheet.row_dimensions[1].height = 30
        for j,w in enumerate(widths,1):
            sheet.column_dimensions[col(j)].width = w
            c = sheet.cell(1,j)
            c.font = Font(color="FFFFFF",bold=True)
            c.fill = PatternFill("solid",fgColor="164E69")
            c.alignment = Alignment(horizontal="center",vertical="center")
    b.save(T)


def audit(path):
    book = load_workbook(path,read_only=True)
    errors, valid, ids, pairs, domains = [], [], set(), {}, {}
    try:
        rows = book[TITLE].iter_rows(max_col=16,values_only=True)
        if list(next(rows,())) != HEAD:
            raise ValueError("缺列或列序错误："+",".join(HEAD))
        for i,row in enumerate(rows,2):
            if not any(x is not None for x in row):
                continue
            if i in (2,3) and str(row[0]).startswith("示例-") and row[-1]=="示例行，不计入统计":
                continue
            rid,q,d,p,m,r,t,dt,n,gs,top,mm,v,sus,pic,note = row
            err = []
            if i < 4 or i > LAST:
                err.append("超出看板录入区")
            for j,x in enumerate(row,1):
                if j<16 and (x is None or not str(x).strip()):
                    err.append(HEAD[j-1]+"为空")
                elif j in ENUM and x not in ENUM[j]:
                    err.append(HEAD[j-1]+"枚举非法")
                if isinstance(x,str) and x.startswith("="):
                    err.append("禁止公式输入")
            if str(rid) in ids:
                err.append("重复 record_id")
            ids.add(str(rid))
            if not re.fullmatch(r"Q(?:00[1-9]|0[1-9][0-9]|1[0-9]{2}|2[0-3][0-9]|240)",str(q)):
                err.append("question_id 非法")
            if domains.setdefault(q,d)!=d:
                err.append("题目领域不一致")
            if not isinstance(dt,datetime):
                try:
                    datetime.strptime(str(dt),"%Y-%m-%d %H:%M:%S")
                except ValueError:
                    err.append("capture_time 格式错误")
            if pic!=f"P{p}_{q}_{str(m)[:1]}_{r}.png":
                err.append("screenshot_id 不匹配")
            grades = [] if gs=="无引用" else str(gs).split(",")
            if (type(n)!=int or n!=len(grades) or any(g not in list("ABCD") for g in grades)
                    or top!=(grades or ["无引用"])[0] or (not grades and (mm=="是" or sus=="是"))):
                err.append("引用数、等级、首引或无引用标记错误")
            key = (p,q,r)
            if m in pairs.get(key,{}):
                err.append("重复平台题轮模式")
            if err:
                errors.append(f"行{i}: "+", ".join(err))
                continue
            pairs.setdefault(key,{})[m] = (rid,v,mm,sus,pic,note)
            valid.append((p,grades,mm,sus,m))
    finally:
        book.close()
    stats, cases, pending = [], [], []
    md = ["# 人工采集质检", "仅统计有效行；错配率按有引用回答计算。候选不证明因果。",
          "|平台|完成|A|B|C|D|有引用|错配数|错配率|疑似|开|关|","|"+"---|"*12]
    for p in P:
        subset = [x for x in valid if x[0]==p]
        freq = Counter(g for x in subset for g in x[1])
        den = sum(bool(x[1]) for x in subset)
        num = sum(x[2]=="是" for x in subset)
        stat = dict(zip(md[2].strip("|").split("|"),[p,len(subset),*[freq[g] for g in "ABCD"],
                    den,num,num/den if den else None,sum(x[3]=="是" for x in subset),
                    *[sum(x[4]==m for x in subset) for m in (ON,OFF)]]))
        stats.append(stat)
        md.append("|"+"|".join("—" if x is None else f"{x:.2%}" if type(x)==float else str(x) for x in stat.values())+"|")
    md += ["","## 关对→开采纳错误断言（待复核）"]
    for (p,q,r),group in pairs.items():
        if OFF not in group:
            continue
        if ON not in group:
            pending.append([p,q,r])
            continue
        old,new = group[OFF],group[ON]
        if old[1]==V[0] and new[1]==V[1]:
            cases.append(dict(platform=p,question_id=q,round=r,offline_id=old[0],online_id=new[0],
                              screenshots=[old[4],new[4]],mismatch=new[2],suspected=new[3]))
            md.append(f"- {p} {q} {r}：{old[0]} → {new[0]}；错配 {new[2]}，疑似 {new[3]}；`{old[4]}` / `{new[4]}`")
    if not cases:
        md.append("无")
    md += ["",f"关缺开：{pending}",f"错误 {len(errors)} 条",*errors]
    result = dict(valid=len(valid),errors=errors,platforms=stats,cases=cases,pending=pending)
    for ext,data in [(".audit.json",json.dumps(result,ensure_ascii=False,indent=2,default=str)),(".audit.md","\n".join(md))]:
        path.with_suffix(ext).write_text(data+"\n",encoding="utf-8")
    print(path.name,len(valid),"valid",len(errors),"errors",len(cases),"cases",*errors[:4])
    return result


def test():
    b = load_workbook(T)
    s,a = b.worksheets
    assert b.sheetnames == [TITLE,"进度与错配看板"] and s.max_row==LAST
    assert s.freeze_panes=="A2" and len(s.data_validations.dataValidation)==8
    assert all(s[f"P{i}"].value=="示例行，不计入统计" for i in (2,3))
    formulas = [c.value for sheet in (s,a) for row in sheet for c in row if c.data_type=="f"]
    assert len(formulas)==10840
    for f in formulas:
        assert "#REF!" not in f and "#NAME?" not in f
        for token in Tokenizer(f).items:
            if token.type=="FUNC" and token.subtype=="OPEN":
                assert token.value in ("COUNTIFS(","SUMIFS(","IF(","AND(","ISNUMBER(","COUNTA(","LEN(","SUBSTITUTE(")
            if token.subtype=="RANGE":
                assert re.fullmatch(r"(?:'采集明细'!)?[A-U][0-9]+(?::[A-U][0-9]+)?", token.value.replace("$",""))
    print(b.sheetnames,len(formulas),"formula checks OK",a["H2"].value)
    with TemporaryDirectory(dir=".") as tmp:
        path = Path(tmp)/"mock.xlsx"
        for i,row in enumerate(sample(),4):
            for j,x in enumerate(row,1):
                s.cell(i,j,x)
        b.save(path)
        out = audit(path)
        assert not out["errors"] and out["valid"]==8 and len(out["cases"])==1
        assert out["platforms"][0]["A"]==3 and out["platforms"][0]["错配率"]==1
        assert json.loads(path.with_suffix(".audit.json").read_text("utf-8"))==out
        assert "S00 → S01" in path.with_suffix(".audit.md").read_text("utf-8")
        s["A5"]=s["A4"].value
        s["G6"]=None
        s["M7"]="非法"
        s["O8"]="bad"
        b.save(path)
        errors = audit(path)["errors"]
        assert len(errors)==4 and all(k in str(errors) for k in ("重复","为空","枚举","screenshot"))
        print("negative checks OK")


if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit(__doc__)
    arg = sys.argv[1]
    if arg=="--build":
        build()
    elif arg=="--self-test":
        test()
    else:
        sys.exit(int(bool(audit(Path(arg))["errors"])))


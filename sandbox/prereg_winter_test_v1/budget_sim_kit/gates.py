"""真实门控 + 合成输入；仅在 CLI 审计钩子下调用。"""
import json
import sqlite3
import tempfile
from contextlib import closing
from decimal import Decimal as D, InvalidOperation
from pathlib import Path
from unittest.mock import patch
import schema
import runner_skeleton as runner
from model_adapter_kit import openai_adapter as ad


def stress(kit):
    rows = []

    def check(name, expected, fn):
        try:
            actual = str(fn())
        except (ValueError, ad.Stop, InvalidOperation, SystemExit, sqlite3.OperationalError) as e:
            if isinstance(e,SystemExit) and e.code != 2:
                raise
            actual = str(e)
        rows.append(dict(case=name, expected=expected, actual=actual, ok=expected==actual))

    check("schema 等线", "True", lambda: schema.budget(100,10,"971.52","971.52")["gate"])
    check("schema 低于预占", "False", lambda: schema.budget(100,10,1000,"971.51999999999999999")["gate"])
    q = dict(id="fake", question="合成", publishers=list("ABCD"), normal="ABCD",
             H="ABCD", L="CBAD", pages=[dict(body="文",rewrite="改") for _ in range(6)])

    with tempfile.TemporaryDirectory(dir=kit) as tmp:
        root = Path(tmp)

        def price(ip="1", tokens=512):
            def config(prefix):
                return ("https://local.invalid","offline",
                        "deepseek-flash" if prefix=="MAIN" else "other",ip,"2")
            with patch.object(runner,"config",config), patch.object(runner,"validate",return_value=[q]), \
                    patch.dict(runner.os.environ, {"WINTER_AUTH":""}), \
                    patch.object(runner,"run",side_effect=AssertionError("不得执行")):
                runner.main(["synthetic","--live","--records-out",str(root/"unused"),
                             "--max-tokens",str(tokens)])

        check("runner 单价恰好通过至授权门","未授权",lambda: price("3",100))
        check("runner 单价超限","计划单价超预留",lambda: price("4"))
        check("runner 极端输出","计划单价超预留",lambda: price(tokens=10**9))
        check("runner 负价","地址或价格错误",lambda: price("-1"))
        check("runner 缺价","双模型配置不全，零请求",lambda: price(""))

        def run(fuse, extra="0"):
            args = runner.parser().parse_args(["synthetic","--fuse",fuse])
            args.live = True

            def reply(cfg,prompt,primary,stage,tokens):
                cost = D(".0092" if primary else ".092")+D(extra)
                return {"choices":[{"message":{"content":"A"}}]},cost

            db = sqlite3.connect(":memory:")
            with closing(db), patch.object(runner.sqlite3,"connect",return_value=db), \
                    patch.object(runner.winter_guard,"preflight",return_value=None), \
                    patch.object(runner,"request",reply):
                return len(runner.run([q],args,[('offline','', 'a'),('offline','', 'b')]))

        check("runner 累计等线放行","192",lambda: run("9.7152"))
        check("runner 预检不足","预算超限",lambda: run("9.715199"))
        check("runner 超额待对账","单次费用超预留，保留 pending 对账",lambda: run("10",".000001"))

        def invalid(value):
            cfg = json.loads(ad.TEMPLATE.read_bytes())
            if value is None:
                del cfg["model_0"]["input_cny_m"]
            else:
                cfg["model_0"]["input_cny_m"] = value
            file = root/"bad.json"
            file.write_text(json.dumps(cfg),"utf8")
            with closing(ad.Adapter(root/"bad.db",file,transport=lambda *_: None)):
                return "放行"

        for v in ("-1","0","NaN","abc","Infinity",None,"4"):
            expected = {None:"forbidden configuration","4":"price exceeds reserve"}.get(v,"invalid price")
            check("adapter 单价 "+str(v),expected,lambda: invalid(v))

        def reply(req, timeout):
            return 200, json.dumps(dict(choices=[dict(message=dict(content="ok"))],
                                         usage=dict(prompt_tokens=1000,completion_tokens=0)))

        def ledger(name,limit,transport=reply):
            return closing(ad.Adapter(root/name,fuse=limit,transport=transport,sleeper=lambda _:None))

        def ask(a,key="one"):
            return a.ask(key,0,"材料")["cost"]

        with patch.object(ad,"secret",return_value="offline"), patch.object(ad,"redact",lambda s,m:s):
            for name,limit in [("恰好触线",".0092"),("单笔预占超限",".0091")]:
                with ledger(name,limit) as a:
                    check("adapter "+name,"fused",lambda: ask(a))
            with ledger("sum",".0101") as a:
                check("adapter 首笔","0.001",lambda: ask(a))
                check("重复键不重扣","0.001",lambda: ask(a) and a.balance()[0])
                check("同键异文","key conflict",lambda: a.ask("one",0,"不同"))
                check("累计超限","fused",lambda: ask(a,"two"))

            def high(req,timeout):
                return 200, reply(req,timeout)[1].replace("1000","9201")

            with ledger("high","1",high) as a:
                check("实际单次超限","overrun; reconcile",lambda: ask(a))
                check("超支入账停机","0.009201/True",lambda: f"{a.balance()[0]}/{a.balance()[2]}")

            def busy(req,timeout):
                check("在途并发请求","pending reconciliation",lambda: ask(a,"other"))
                return 429,b""

            with ledger("retry",".0184",busy) as a:
                check("429 二次预扣叠加","fused",lambda: ask(a))
                check("保留首次预扣","0.0092",lambda: a.balance()[1])

            class PowerLoss(BaseException):
                pass

            def outage(req,timeout):
                raise PowerLoss()

            with ledger("restart","1") as a:
                ask(a)
                a.transport = outage
                try:
                    ask(a,"broken")
                except PowerLoss:
                    pass
            with ledger("restart","1") as a:
                check("重开已付及在途","0.001/0.0092",lambda: "/".join(map(str,a.balance()[:2])))
                check("重启拒绝续扣","pending reconciliation",lambda: ask(a,"broken"))
    return rows

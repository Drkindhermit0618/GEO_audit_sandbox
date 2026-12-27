"""Offline preflight."""
import argparse, sys, json
import schema

def validate(args):
    rows = []
    try:
        rows = schema.read(args.input)
        schema.check(rows,args.allow_mock)
        error = '' if args.max_tokens > 0 else 'max-tokens 必须为正'
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as e:
        error = str(e)
    if not isinstance(rows, list):
        rows = []
    b = schema.budget(len(rows),args.multiplier,args.cap,args.fuse)
    ok = not error and b['gate']
    report = dict(ok=ok,error=error,n=len(rows),mock=args.allow_mock,budget=b)
    print(json.dumps(report,ensure_ascii=False))
    print(f"## 体检：{'通过' if ok else '拦截'} · {len(rows)} 题 · 预计 {b['total_calls']} 次 · 预占 ¥{b['reserve_cny']} / {args.cap} · 熔断 ¥{args.fuse} · {error or ('预算超限' if not ok else '需人工核验来源与语义')}",file=sys.stderr)
    if not ok:
        raise SystemExit(2)
    return rows

def amount(value):
    from decimal import Decimal, InvalidOperation
    try:
        if Decimal(value).is_finite() and Decimal(value) > 0:
            return value  # preserve sub-cent precision through validation and settlement
    except InvalidOperation:
        pass
    raise argparse.ArgumentTypeError('金额须为有限正数')


def parser():
    p = argparse.ArgumentParser(description="正式 100 题（4 领域×25 题），双模最多 19,200 次，路线 B 约 ¥17.10–94.08，默认 cap/fuse=1000/1000")
    p.add_argument('input')
    p.add_argument('--allow-mock',action='store_true')
    p.add_argument('--multiplier',type=int,choices=range(1,101),default=10)
    p.add_argument('--cap',type=amount,default=1000)
    p.add_argument('--fuse',type=amount,default=1000)
    p.add_argument('--max-tokens',type=int,default=512)
    return p

if __name__=='__main__':
    validate(parser().parse_args())


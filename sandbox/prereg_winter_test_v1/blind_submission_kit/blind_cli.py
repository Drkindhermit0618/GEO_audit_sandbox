"""Offline CLI. Use -B to avoid bytecode writes."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blind_engine as e
import argparse

def main():
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest="cmd",required=True)
    for cmd,flags in [("scan","input-dir report-json report-md"),
                      ("redact-bundle","input-dir output-dir"),("verify","source-dir bundle-dir")]:
        p=sub.add_parser(cmd)
        for flag in flags.split():
            p.add_argument("--"+flag,required=True)
        p.add_argument("--rules-json")
        if cmd=="redact-bundle":
            p.add_argument("--force",action="store_true")
    a=ap.parse_args()
    try:
        patterns=e.rules(a.rules_json)
        if a.cmd=="scan":
            root=e.safe(a.input_dir)
            r=e.scan(root,patterns)
            paths=[e.safe(a.report_json),e.safe(a.report_md)]
            e.need(paths[0]!=paths[1])
            for path in paths:
                e.separate(root,path)
                e.need(not path.exists(),"report exists")
            for path,data in zip(paths,[e.encode(r),e.markdown(r).encode()]):
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open("xb") as out:
                    out.write(data)
        elif a.cmd=="verify":
            r=e.verify(e.safe(a.source_dir),e.safe(a.bundle_dir),patterns)
        else:
            r=e.bundle(e.safe(a.input_dir),e.safe(a.output_dir),patterns,a.force)
        print({k:v for k,v in r.items() if k!="hits"})
        return 3 if r["ERROR"] else 0
    except (ValueError,OSError,TypeError,KeyError,AttributeError,RuntimeError) as ex:
        print("Rejected:",ex,file=sys.stderr)
        return 2
    finally:
        print("socket.events",len(e.events),"API=0 CNY=0.00")

if __name__=="__main__":
    sys.exit(main())

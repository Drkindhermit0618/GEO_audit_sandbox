"""Offline fleet CLI. Relative destinations are kit-relative."""
import sys
sys.dont_write_bytecode = True
import fleet_engine as e
import argparse, json

def main(argv=None, cleanup=False):
    parser = argparse.ArgumentParser()
    if cleanup:
        sub = parser
        sub.add_argument('--dry-run',action='store_true')
    else:
        cmds = parser.add_subparsers(dest='cmd',required=True)
        cmds.add_parser('discover')
        v = cmds.add_parser('verify')
        v.add_argument('--output-dir',required=True)
        sub = cmds.add_parser('run-gate')
        sub.add_argument('--force',action='store_true')
        sub.add_argument('--suite-filter')
    sub.add_argument('--output-dir',required=True)
    a = parser.parse_args(argv)
    try:
        if cleanup:
            print(e.rollback(a.output_dir,a.dry_run))
            return 0
        if a.cmd=='discover':
            suites = e.discover()
            complete = len(suites)==24 and 'parent' in suites and all(suites.values())
            print(json.dumps(dict(suites=suites,count=len(suites),complete=complete),indent=2))
            return 0 if complete else 3
        if a.cmd=='verify':
            print('verified',e.verify(a.output_dir)['verdict'])
            return 0
        d = e.prepare(a.output_dir,a.force)
        if a.suite_filter=='synthetic':
            s = e.smoke()
        else:
            before = e.integrity()
            suites = e.discover()
            if a.suite_filter is not None:
                suites = {a.suite_filter:suites[a.suite_filter]}
            rows = [e.run_suite(k,v) for k,v in suites.items()]
            s = e.summary(rows,before,e.integrity(),'filtered' if a.suite_filter else 'full',len(e.events))
        e.save(d,s,a.force)
        print(e.encode(s).decode())
        return 0 if s['verdict']=='GO' else 3
    except (ValueError,OSError,KeyError,TypeError,AttributeError,OverflowError,RecursionError) as ex:
        print('rejected:',ex,file=sys.stderr)
        return 2

if __name__=='__main__':
    sys.exit(main())

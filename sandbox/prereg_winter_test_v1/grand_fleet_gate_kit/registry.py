"""Pinned pre-development inventory."""
from guard import HOME, ROOT, BOX, Path, check, plain, sha, need, baseline


def inventory(files):
    result = {'parent':'verify_p1.py'}
    for name in sorted(files):
        p = Path(name)
        if len(p.parts)==3 and p.match('test_*.py'):
            key = p.parent.name
            need(key not in result and key!=ROOT.name)
            result[key] = p.name
    need(len(result)==30 and HOME.name+'/verify_p1.py' in files)
    return result


REG = inventory(baseline()['parent'])


def snapshot():
    def group(paths):
        d = {}
        def visit(p):
            if p==ROOT:
                return
            need(p.name.lower() not in ('test','held_out'))
            plain(p)
            if p.is_dir():
                for child in sorted(p.iterdir()):
                    visit(child)
            elif p.exists():
                d[p.relative_to(BOX).as_posix()] = sha(p.read_bytes())
        for path in paths:
            visit(check(path,BOX))
        return d
    roots = [BOX/x for x in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')]
    return dict(protected=group(roots+[HOME/'PREREGISTRATION_PROTOCOL.md']),parent=group([HOME]))


def compare(a,b):
    return {k:[len(y.keys()-x.keys()),len(x.keys()-y.keys()),sum(x[i]!=y[i] for i in x.keys()&y.keys())]
            for k,x in a.items() for y in [b[k]]}


def mirror(tmp,name):
    if name=='winter_rehearsal_kit':
        # This kit requires a workspace outside the mirror's repository root.
        tmp = tmp/'r'/'sandbox'
    old = baseline()
    files = old['parent']
    prefix = HOME.name+'/'+name+'/'
    wanted = {k for k in files if k.startswith(prefix)}
    if name in ('suite_master_check_kit','winter_ops_runbook_kit','winter_rehearsal_kit','full_fleet_gate_kit'):
        import json
        f = HOME/name/('before.json' if name=='suite_master_check_kit' else 'baseline.json')
        ref = json.loads(f.read_bytes())
        if 'parent' in ref:
            wanted.update(k if k.startswith(HOME.name+'/') else HOME.name+'/'+k for k in ref['parent'])
        else:
            wanted.update(ref)
        wanted.update(old['protected'])
    elif name in ('blind_hint_kit','suite_health_kit','budget_sim_kit','stats_sensitivity_kit','geo_briefing_kit'):
        wanted.update(k for k in files if k.endswith(('.py','.json','.xlsx','.csv','.md')))
        wanted.update(old['protected'])
    else:
        wanted.update(k for k in files if len(Path(k).parts)==2 and k.endswith(('.py','.json','.csv','.md')))
    if name in ('parent','answer_blind_kit','model_adapter_kit','paper_tables_kit','paper_consistency_kit',
                'winter_collab_kit'):
        wanted.update(k for k in old['protected'] if k.startswith(('runs/dev_inputs.json','materials/','dryrun/clean_dev_v1/')))
    if name in ('pillar_bridge_kit','paper_consistency_kit','winter_collab_kit'):
        wanted.update(k for k in files if k.endswith(('.py','.json','.csv','.xlsx','.md')))
    known = files | old['protected']
    dirs = set()
    for k in sorted(wanted):
        need(k in known,k)
        dst = tmp/k
        if dst.parent not in dirs:
            dst.parent.mkdir(parents=True,exist_ok=True)
            dirs.add(dst.parent)
        dst.write_bytes((BOX/k).read_bytes())
        need(sha(dst.read_bytes())==known[k],k)
    return tmp/HOME.name/('' if name=='parent' else name)/REG[name]


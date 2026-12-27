"""Pinned pre-development inventory."""
from isolation import HOME, ROOT, BOX, Path, check, plain, sha, need, baseline


def inventory(files):
    result = {'parent':'verify_p1.py'}
    for name in sorted(files):
        p = Path(name)
        if len(p.parts)==3 and p.match('test_*.py'):
            key = p.parent.name
            need(key not in result and key!=ROOT.name)
            result[key] = p.name
    need(len(result)==37 and HOME.name+'/verify_p1.py' in files)
    return result


REG = inventory(baseline()['parent'])


def mirror(tmp,name):
    if name=='winter_rehearsal_kit':
        # This kit requires a workspace outside the mirror's repository root.
        tmp = tmp/'r'/'sandbox'
    old = baseline()
    files = old['parent']
    prefix = HOME.name+'/'+name+'/'
    wanted = {k for k in files if k.startswith(prefix)}
    if name in ('suite_master_check_kit','winter_ops_runbook_kit','winter_rehearsal_kit','full_fleet_gate_kit','grand_fleet_gate_kit'):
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
        dst.write_bytes(check(BOX/k,BOX).read_bytes())
        need(sha(dst.read_bytes())==known[k],k)
    return tmp/HOME.name/('' if name=='parent' else name)/REG[name]


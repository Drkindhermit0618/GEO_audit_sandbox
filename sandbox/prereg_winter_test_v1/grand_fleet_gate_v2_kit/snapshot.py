import os,sys,stat,json,hashlib
from pathlib import Path
ROOT=Path(__file__).absolute().parent
HOME=ROOT.parent
BOX=HOME.parent
EXCLUDE={'grand_fleet_gate_v2_kit','human_arbitration_desk_kit','citation_archive_auditor_kit','held_out','test'}
def require(ok,msg='invalid'):
    if not ok: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def plain(p):
    s=p.lstat()
    require(not getattr(s,'st_file_attributes',0)&1024 and
            (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) and s.st_nlink==1),str(p))
    return stat.S_ISDIR(s.st_mode)
def snapshot():
    def group(paths):
        out={}
        def visit(p):
            if p.name.casefold() in EXCLUDE: return
            if plain(p):
                for child in p.iterdir(): visit(child)
            else: out[p.relative_to(BOX).as_posix()]=sha(p.read_bytes())
        for p in paths: visit(p)
        return out
    for p in (BOX,HOME,BOX/'materials'): plain(p)
    roots=[BOX/x for x in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2')]
    return dict(protected=group(roots+[HOME/'PREREGISTRATION_PROTOCOL.md']),parent=group([HOME]))
def compare(a,b):
    return {k:[len(x.keys()-y.keys()),len(y.keys()-x.keys()),sum(x[i]!=y[i] for i in x.keys()&y.keys())]
            for k,x in a.items() for y in [b[k]]}

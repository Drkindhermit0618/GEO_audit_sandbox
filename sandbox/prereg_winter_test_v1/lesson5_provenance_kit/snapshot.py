"""PRE_COLLECTION_AUDIT / SYNTHETIC_REHEARSAL"""
import sys
events = []

def guard(event, args):
    if event.startswith(('socket.', 'http.client.', 'urllib.')):
        events.append(event)
        raise PermissionError(event)

sys.addaudithook(guard)
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parent
EXCLUDE = {'lesson5_' + s + '_kit' for s in ('provenance','figure_spec','briefing')}

def snapshot(parent):
    base = parent.parent
    protected, existing = {}, {}

    def visit(p, table):
        if p.name in EXCLUDE or p.name == 'held_out' or p == base/'materials/test':
            return
        if p.is_symlink() or p.is_junction():
            raise ValueError(p)
        if p.is_dir():
            for child in sorted(p.iterdir()):
                visit(child, table)
        else:
            table[p.relative_to(base).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()

    for name in ('dryrun','runs','materials/dev','materials/dev_winter','materials/dev_winter_v2'):
        visit(base/name, protected)
    visit(parent/'PREREGISTRATION_PROTOCOL.md', protected)
    visit(parent, existing)
    assert len(protected) == 620
    return dict(protected=protected, parent=existing)

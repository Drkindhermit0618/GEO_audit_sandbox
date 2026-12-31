"""检查本目录发布文件，离线模拟回退新增文件。"""
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote

from build import HERE, load

root = HERE.parents[1]
names = re.findall(r'(?:指导教师：|\*\*)([一-龥]{2,4})(?=，准聘|\*\*（负责人，|\*\*（成员，)',
                   (root/'AGENTS.md').read_text(encoding='utf-8-sig'))
assert len(names) == 5
pattern = re.compile('|'.join(names)+r'|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z]:[\\/](?!/)|(?<![\w.])/(?:Users|home|mnt|tmp)/', re.I)
sha = lambda b: hashlib.sha256(b).hexdigest()
files = sorted(p for p in HERE.iterdir() if p.is_file() and p.suffix != '.log')
for p in files:
    b = p.read_bytes()
    text = b.decode('utf-8-sig')
    assert not pattern.search(unquote(text)), p.name
    if p.suffix == '.csv':
        assert not re.search(r'human_note|wrong|traceable|page_grade|adoption|[?&](?:token|signature|sessionid)=', unquote(text), re.I)
    print(p.relative_to(root).as_posix(),len(b),sha(b),text.splitlines()[0])
print('privacy hits 0')
packs = load()
import combine_live_13 as c

unique = {(g[0][0][0],g[0][0][4]):g for gs in packs.values() for g in gs}
wrap = [sum(c.ag.citation_host(p[6]) in c.ag.WRAPPER_HOSTS for p,_ in g) for g in unique.values()]
assert (sum(bool(x) for x in wrap),sum(wrap)) == (27,128)
assert all('query=' in p[6] or 'lemmaId=' in p[6] for g in unique.values() for p,_ in g if c.ag.citation_host(p[6]) == 'vt.quark.cn')
for f, expected in zip(c.FILES,c.PUBLISHED):
    assert sha(f.read_bytes()) == expected
print('13/13 source SHA match; wrapper 27/128')
# 新增包的逆补丁只在临时副本上执行。保留批次副本作为不变对照。
diff = subprocess.check_output(['git','diff','--binary','24bc10e46186cc6cdaf66592df44d24bf09c1e8c','--',HERE.relative_to(root).as_posix()],cwd=root)
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    def snapshot():
        return {p.relative_to(base).as_posix():sha(p.read_bytes()) for p in base.rglob('*') if p.is_file()}
    control = base / c.FILES[-1].name
    control.write_bytes(c.FILES[-1].read_bytes())
    before = snapshot()
    for opt in ([],['--reverse']):
        subprocess.run(['git','apply',*opt,'-'],input=diff,cwd=base,check=True)
        if not opt:
            assert all((base/p.relative_to(root)).read_bytes() == p.read_bytes() for p in files)
    assert before == snapshot()
    print('rollback SHA before/after',before[control.name],sha(control.read_bytes()),'identical')

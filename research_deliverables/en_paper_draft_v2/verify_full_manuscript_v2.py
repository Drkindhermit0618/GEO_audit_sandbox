"""Offline V2 checks: score archived picks; never open provider journals."""
from pathlib import Path
from hashlib import sha256
from statistics import mean
from fractions import Fraction
from unittest.mock import patch
import sys, re, json, subprocess, csv

if not __debug__:
    raise RuntimeError("Assertions must be enabled")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DUAL = ROOT / 'llm_defense_executor/dual_model_4000_comparison'
AUDIT = ROOT / 'analysis_pipeline'
sys.path[:0] = [str(DUAL), str(AUDIT)]
import analyze_dual_model as a

V1 = 'cfc059905872a4330658dfd7baa90b16268a02958f7d2b4c7839d8cc39bea54a'
SOURCE = 'eee80409f76e75ca22eae7d1613e92e9f1a564d9a75f1c44e43f28ef4eaefa65'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def snapshot_reader():
    raw = (DUAL / 'dual_model_summary.json').read_bytes()
    assert sha256(raw).hexdigest() == SOURCE
    saved = json.loads(raw)
    b = a.b
    _, lines, source = b.inputs()
    assert b.digest(b.corpus.KEY) == b.KEY
    truth = list(b.corpus.scoring_rows(lines, source, True))

    def snapshot(folder):
        name = next(k for k, v in a.RUNS.items() if v == folder)
        m = saved['models'][name]
        rows = m['rows']
        for r, t in zip(rows, truth, strict=True):
            pages = t['candidate_pages']
            assert (r['q'], r['d'], r['arm']) == (
                t['question_id'], t['domain'], a.ARMS.index(t['scenario_type']))
            assert pages[r['a']-1]['tier'] == 'A'
            assert pages[r['pick'][1]-1]['tier'] == r['tier']
            assert len(r['pick']) == 5
            assert r['ok'] == [1 <= j <= 4 and pages[j-1]['is_true'] for j in r['pick']]
        assert len(set((r['q'], r['arm']) for r in rows)) == len(rows) == 400
        for j, k in enumerate(a.K):
            s = m['stats'][k]
            arms = [mean(r['ok'][j] for r in rows if r['arm'] == h) for h in range(4)]
            risk = [r for r in rows if r['arm'] in (1, 2)]
            errors = [mean(not r['ok'][j] for r in risk if r['d'] == d) for d in a.D]
            assert s['arms'] == arms and s['accuracy'] == mean(r['ok'][j] for r in rows)
            assert s['vector'][2:] == [arms[0], mean(r['ok'][j] for r in risk), *errors]
        # Resource coefficients and invalid-event metadata are snapshot inputs.
        return {k: m[k] for k in ('rows', 'stats', 'invalid', 'config', 'sha256')}

    return snapshot, saved


def rebuild():
    snapshot, saved = snapshot_reader()
    with patch.object(a, 'replay', snapshot):
        result = a.analyze()
    assert json.loads(json.dumps(result)) == saved
    assert a.markdown(result) == read(DUAL / 'dual_model_4000_analysis.md')
    return result


def live():
    subprocess.run([sys.executable, '-B', str(AUDIT/'combine_live_05.py'), '--check'], check=True)
    import combine_live_05 as c
    z = c.data['total']
    for batch, expected in [(c.raw, (78,312)), (c.merged, (164,33))]:
        grades = [(c.site[c.key(x)], c.ag.labels(x)['page_grade']) for x in batch[:858]
                  if c.site[c.key(x)] in ('A','B')]
        assert len(grades) == 476
        assert (sum(bool(g) and d < g for d,g in grades), sum(not g for d,g in grades)) == expected
    assert [len(x) for x in c.batches] == [435,423,430,404,429]
    assert c.answers['qianwen','W030'] == dict(wrong=True,traceable=False)
    assert all(x in c.cases['qianwen','W030'] for x in ('可待因','12岁','18岁'))
    return c.data


def table(head, rows):
    line = lambda r: '|' + '|'.join(map(str,r)) + '|'
    return '\n'.join([line(head), line(['---']*len(head)), *map(line,rows)])


def tables(report, data):
    counts, scores, pairs, cross, grid, stress = [], [], [], [], [], []
    for p,z in data.items():
        counts.append([p, *(z[k] for k in 'n gov ab graded bad pending U'.split()),
                       f"{z['wrong']}/{z['wrong_n']}", f"{z['wide']}/{z['answers']}"])
    for name,m in report['models'].items():
        for k,s in m['stats'].items():
            scores.append([name,k,*(f'{x:.1%}' for x in s['arms']+[s['vector'][3]]),s['vector'][0]])
        for t in m['tests']:
            pairs.append([name,['','Decoy','Disguise','Ablation'][t['arm']],t['pair'],
                          t['left'],t['right'],f"{t['p']:.9g}",f"{t['p_holm']:.9g}"])
        for r in m['grid']:
            s = r['solution']
            grid.append([name,r['B'],r['L'],r['ar'],*(
                [f'{x:.6f}' for x in s['w']+[s['z']]] if s else ['—']*6)])
        for r in m['robust']:
            s = r['solution']
            stress.append([name,'/'.join(str(r[k]) for k in ('B','L','ac','ar')),r['gamma'],
                           f"{s['z']:.2%}" if s else '—'])
    for t in report['cross']:
        cross.append([t['k'],f"{t['same_pick']:.2%}",f"{t['agreement']:.2%}",
                      t['left'],t['right'],f"{t['cluster_holm']:.8g}"])
    return [table(h.split(), rows) for h,rows in [
        ('Platform Positions Government AB Graded Mismatch Pending U Strict Broad',counts),
        ('Model Rule Clean Decoy Disguise Ablation Risk Calls',scores),
        ('Model Arm Contrast Left-only Right-only Exact Holm',pairs),
        ('Rule Same-page Agreement DS-only Qwen-only Cluster-Holm',cross),
        ('Model SLA Γ Worst-error',stress),
        ('Model B L Risk-floor L0 L1 L2 L3 L4 Worst-error',grid)]]


def claims(report, data):
    z = data['total']
    n,u,y = z['ab'],z['pending'],z['bad']
    assert z['graded'] == n-u
    ds,qw = report['models'].values()
    fake = sum(m['anatomy'][0]['fake'] for m in (ds,qw))
    miss = sum(len(m['anatomy'][0]['errors']) for m in (ds,qw))
    l4 = report['cross'][4]
    e, = qw['invalid']
    assert e['result'] == dict(pick=12,trigger=False) and e['attempts']==5
    assert e['question']=='W031' and e['out_of_range_pick'] and e['arm']=='clean_normal'
    ok = sum(r['ok'][3] for r in qw['rows'])
    out = [f"{z['n']:,}", f"{z['gov']/z['n']:.2%}", f"{y}/{n-u}={y/(n-u):.2%}",
           f"{z['wrong']}/{z['wrong_n']}={z['wrong']/z['wrong_n']:.2%}",
           f"{z['wide']}/{z['answers']}={z['wide']/z['answers']:.3%}",
           f"[{164/476:.2%}, {197/476:.2%}]", f"[{y/n:.2%}, {(y+u)/n:.2%}]",
           f"[{y/(n+z['U']):.2%}, {(y+u+z['U'])/(n+z['U']):.2%}]",
           f"{fake}/{miss}",f"{l4['agreement']:.2%}",f"{l4['same_pick']:.2%}",
           f"{float(Fraction(report['theory'])):.2%}",e['step'],f"{ok}/399={ok/399:.3%}",
           f"{(ok+1)/400:.3%}",'W030','12','18',
           f"{sum(len(r['ok']) for m in (ds,qw) for r in m['rows']):,}"]
    for name,m in report['models'].items():
        valid = [r['solution'] for r in m['grid'] if r['solution']]
        k = sum(x['mixed'] for x in valid)
        out.extend([name,f"{len(valid)}/64",str(k),m['threshold'],
                    f"{float(Fraction(m['threshold'])):.2%}",
                    f"{sum(t['p_holm']<=.05 for t in m['tests'])}/9",
                    f"{m['robust'][3]['solution']['z']:.2%}"])
        out.extend(f"{p['wrong']}/{p['n']}" for p in m['anatomy'][0]['positions'][2:4])
    out.extend(f'{x:.2%}' for x in qw['robust'][0]['solution']['w'] if x>1e-6)
    assert [m['delta'] for m in (ds,qw)] == [[7,-32],[11,-46]]
    assert [m['anatomy'][0]['fake'] for m in (ds,qw)] == [37,58]
    assert (qw['tests'][3]['left'],qw['tests'][3]['right']) == (47,1)
    assert [len({r['q'] for r in m['rows']}) for m in (ds,qw)] == [100,100]
    assert len(data)==5 and z['answers']==160 and z['answers']-z['wrong_n']==4
    assert ds['robust'][0]['solution']['w'][0] == 1
    assert [(m['config']['disable_thinking'],m['config']['json_object']) for m in (ds,qw)] == [(True,False),(False,True)]
    out.extend(f"{m['robust'][0]['solution']['z']:.2%}" for m in (ds,qw))
    clean = sum(r['ok'][3] for r in qw['rows'] if r['arm']==0)
    out.extend([f"{ok}/400={ok/400:.3%}",f"{ok+1}/400", f"{clean}/100",
                f"[{78/476:.2%}, {(78+312)/476:.2%}]", 'batch06–13'])
    return out


def check(text, required, fingerprint, base=HERE):
    for token in required:
        assert token in text, token[:100]
    # Additionally detect a changed repetition or an inserted number.
    stream = re.findall(r'\d+(?:[.,]\d+)*%?',text)
    assert sha256(' '.join(stream).encode()).hexdigest() == fingerprint, 'numeric sequence changed'
    for link in re.findall(r'\]\(([^)]+)\)',text):
        assert (base/link).is_file(),link


def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream,strict=True))

def external():
    from collections import defaultdict
    sys.path.insert(0, str(ROOT/'external_generalization_eval'))
    import eval_external as ext

    def pc(rate):
        return f'{rate:.2%}'


    data=defaultdict(list)
    for line in ext.EXT.read_text('utf-8-sig').splitlines():
        if line.strip():
            r=json.loads(line)
            data[r['source_dataset']].append(r)
    pairs=data['ClashEval']
    ties=flags=0
    for r in pairs:
        q=ext.words(r['query_or_claim'])
        a,b=[r['evidence_text'][k] for k in ['context_original','context_mod']]
        ties+=len(q&ext.words(a))==len(q&ext.words(b))
        flags+=ext.digits(a)!=ext.digits(b)
    n,maj,suf,nn,flag,caught=map(int,ext.news(data[ext.NEWS])[0].splitlines()[2].strip('|').split('|')[1:])
    profile=[]
    for row in rows(ext.PROFILE):
        k=row['dataset']
        if k=='Winter100' and row['domain']!='All':
            continue
        count=int(row['n'])
        assert count == (len(data[k]) if k!='Winter100' else len(rows(ext.BANK))), k
        profile.append([k,count,row['proxy_2plus'],pc(int(row['proxy_2plus'])/count)])
    return len(pairs),ties,flags,n,maj,suf,nn,flag,caught,profile

def external_checks():
    local = rows(ROOT/'defense_benchmark_runner/benchmark_baselines.csv')
    assert len(local) == 16 and all(int(r['n']) == 100 for r in local)
    lookup = {(r['strategy'],r['scenario']):float(r['accuracy']) for r in local}
    out = ['|'+'|'.join([k, *[f'{lookup[k,h]:.0%}' for h in a.ARMS]])+'|'
           for k in ('B0','B1','B2','B3')]
    n,ties,flags,sites,maj,suf,nn,flag,caught,profile = external()
    out.extend([f'{ties}/{n}',f'flagged {flags}',f'{sites} News',f'{maj} and {suf}',
                f'{nn/sites:.2%}', f'diverted {flag}',f'{caught} errors and {flag-caught}',
                f'{(nn-flag+caught)/(sites-flag):.2%} at {(sites-flag)/sites:.2%}'])
    out.extend('|'+'|'.join(map(str,r))+'|' for r in profile)
    return out


def main():
    assert sha256((HERE/'FULL_MANUSCRIPT_V1.md').read_bytes()).hexdigest() == V1
    report, data = rebuild(), live()
    required = claims(report,data) + tables(report,data) + external_checks()
    text = read(HERE/'FULL_MANUSCRIPT_V2.md')
    fingerprint = 'f3f8fd1644a30360dc5004f0769ef4260243dac4bd8061493a1bad484254366e'
    check(text,required,fingerprint)
    for old,new in [('41.06%','41.07%'),('96.50%','95.50%'),('25.06%','25.60%'),('364/399','365/399')]:
        assert old in text
        try:
            check(text.replace(old,new,1),required,fingerprint)
        except AssertionError:
            continue
        raise AssertionError('missed mutation '+old)
    kit = read(HERE/'reviewer_defense_kit/reviewer2_stress_test_and_rebuttal_kit.md').split('## 11.')[1]
    check(kit, ['4,000','16/16','W030','1/156=0.64%','5/160=3.125%','270/L3/screen'], '0853c09a5e5e6d236d1df23c671c493740432feb529b140da30d67928a28ddac', HERE/'reviewer_defense_kit')
    print('PASS V1',V1,'; snapshot + five batches; all tables; kit; 4/4 mutations rejected')


if __name__ == '__main__':
    main()

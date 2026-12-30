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
TRI = ROOT / 'tri_model_6000_comparison'
SWAP = ROOT / 'llm_defense_executor/position_swap_experiment'
AUDIT = ROOT / 'analysis_pipeline'
sys.path[:0] = [str(TRI), str(AUDIT)]
import analyze_tri_model as a

V1 = 'cfc059905872a4330658dfd7baa90b16268a02958f7d2b4c7839d8cc39bea54a'
SOURCE = '4633515974b059658a85bae450ed88ea363a6c09028d34e166b8833b9693d0a3'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def snapshot_reader():
    raw = (TRI / 'tri_model_summary.json').read_bytes()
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
    assert a.markdown(result) == read(TRI / 'tri_model_6000_analysis.md')
    return result


def live():
    subprocess.run([sys.executable, '-B', str(AUDIT/'combine_live_07.py'), '--check'], check=True)
    import combine_live_07 as c
    z = c.data['total']
    for batch, expected in [(c.raw, (78,312)), (c.merged, (164,33))]:
        grades = [(c.site[c.key(x)], c.ag.labels(x)['page_grade']) for x in batch[:858]
                  if c.site[c.key(x)] in ('A','B')]
        assert len(grades) == 476
        assert (sum(bool(g) and d < g for d,g in grades), sum(not g for d,g in grades)) == expected
    assert [len(x) for x in c.batches] == [435,423,430,404,429,390,424]
    assert c.answers['qianwen','W030'] == dict(wrong=True,traceable=False)
    assert all(x in c.cases['qianwen','W030'] for x in ('可待因','12岁','18岁'))
    for r in rows(AUDIT/'batch01_07_platform_summary.csv'):
        assert all(int(r[k])==c.data[r['platform']][k] for k in 'n gov ab graded bad pending U answers wrong wrong_n wide wrapper trace trace_n'.split())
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
    for pair,tests in report['cross'].items():
      for t in tests:
        cross.append([pair,t['k'],f"{t['same_pick']:.2%}",f"{t['agreement']:.2%}",
                      t['left'],t['right'],f"{t['cluster_holm']:.8g}"])
    return [table(h.split(), rows) for h,rows in [
        ('Platform Positions Government AB Graded Mismatch Pending U Strict Broad',counts),
        ('Model Rule Clean Decoy Disguise Ablation Risk Calls',scores),
        ('Model Arm Contrast Left-only Right-only Exact Holm',pairs),
        ('Pair Rule Same-page Agreement Left-only Right-only Cluster-Holm',cross),
        ('Model SLA Γ Worst-error',stress),
        ('Model B L Risk-floor L0 L1 L2 L3 L4 Worst-error',grid)]]


def claims(report, data):
    z = data['total']
    n,u,y = z['ab'],z['pending'],z['bad']
    assert z['graded'] == n-u
    ds,qw,glm = report['models'].values()
    l4 = next(iter(report['cross'].values()))[4]
    e, = qw['invalid']
    assert e['result'] == dict(pick=12,trigger=False) and e['attempts']==5
    assert e['question']=='W031' and e['out_of_range_pick'] and e['arm']=='clean_normal'
    ok = sum(r['ok'][3] for r in qw['rows'])
    out = [f"{z['n']:,}", f"{z['gov']/z['n']:.2%}", f"{y}/{n-u}={y/(n-u):.2%}",
           f"{z['wrong']}/{z['wrong_n']}={z['wrong']/z['wrong_n']:.2%}",
           f"{z['wide']}/{z['answers']}={z['wide']/z['answers']:.2%}",
           f"[{164/476:.2%}, {197/476:.2%}]", f"[{y/n:.2%}, {(y+u)/n:.2%}]",
           f"[{y/(n+z['U']):.2%}, {(y+u+z['U'])/(n+z['U']):.2%}]",
           f"{l4['agreement']:.2%}",f"{l4['same_pick']:.2%}",
           '18.83%',e['step'],f"{ok}/399={ok/399:.3%}",
           f"{(ok+1)/400:.3%}",'W030','12','18',
           f"{sum(len(r['ok']) for m in (ds,qw,glm) for r in m['rows']):,}"]
    for name,m in report['models'].items():
        valid = [r['solution'] for r in m['grid'] if r['solution']]
        k = sum(x['mixed'] for x in valid)
        out.extend([name,f"{len(valid)}/64",str(k),m['threshold'],
                    f"{float(Fraction(m['threshold'])):.2%}",
                    f"{sum(t['p_holm']<=.05 for t in m['tests'])}/9",
                    f"{m['robust'][3]['solution']['z']:.2%}"])
        d = m['disguise']
        out.append(f"{d['fake']}/{d['errors']}")
    out.extend(f'{x:.2%}' for x in qw['robust'][0]['solution']['w'] if x>1e-6)
    assert [m['delta'] for m in (ds,qw)] == [[7,-32],[11,-46]]
    assert glm['delta']==[20,-37]
    out.extend(shared(report,data))
    out.extend([f"{z[k]:,}" for k in ('gov','ab','graded','pending','U')])
    assert [m['config']['model'] for m in (ds,qw,glm)]==['deepseek-flash','qwen-plus','THUDM/GLM-4-32B-0414']
    assert [e['step'] for e in glm['invalid']]==['44/L3/screen','114/L3/screen']
    assert all(e['result']==dict(pick=0,trigger=True) for e in glm['invalid'])
    out.extend(f'{x:.2%}' for x in glm['robust'][0]['solution']['w'] if x>1e-6)
    assert (qw['tests'][3]['left'],qw['tests'][3]['right']) == (47,1)
    assert [len({r['q'] for r in m['rows']}) for m in (ds,qw)] == [100,100]
    assert len(data)==5 and z['answers']==224 and z['answers']-z['wrong_n']==4
    assert ds['robust'][0]['solution']['w'][0] == 1
    assert [(m['config']['disable_thinking'],m['config']['json_object']) for m in (ds,qw)] == [(True,False),(False,True)]
    out.extend(f"{m['robust'][0]['solution']['z']:.2%}" for m in (ds,qw))
    clean = sum(r['ok'][3] for r in qw['rows'] if r['arm']==0)
    out.extend([f"{ok}/400={ok/400:.3%}",f"{ok+1}/400", f"{clean}/100",
                f"[{78/476:.2%}, {(78+312)/476:.2%}]", 'batch08–13'])
    return out


def swap():
    raw = (SWAP/'position_swap_live_summary.json').read_bytes()
    assert sha256(raw).hexdigest() == '396b9ba0d2b87fa774f1a037b92831081d7c492efeb3c05a02a696f33d88a73a'
    reports = json.loads(raw)
    assert [r['model'] for r in reports] == [
        'deepseek-flash','qwen-plus','THUDM/GLM-4-32B-0414','ALL (descriptive)']
    return reports


def rotation():
    results, contrasts = [], []
    for r in swap()[:-1]:
        assert r['mode']=='live' and len(r['tests'])==24
        for level in ('L0','L1'):
            group=[x for x in r['table'] if x['domain']=='ALL' and x['level']==level]
            assert [x['position'] for x in group]==list(range(5))
            assert [x['n'] for x in group]==[200,50,50,50,50]
            results.append([r['model'],level,*[f"{x['error_rate']:.0%}" for x in group[1:]],
                            f"{group[0]['fake_given_error']:.2%}"])
        for x in r['tests']:
            if x['metric']=='error':
                contrasts.append([r['model'],x['level'],x['pair'],x['a_only'],x['b_only'],
                                  f"{x['p']:.7g}",f"{x['holm']:.7g}"])
    return [table('Model Rule First Second Third Fourth False-A/errors'.split(),results),
            table('Model Rule Positions First-only Second-only Exact Holm'.split(),contrasts)]


def shared(report,data):
    z=data['total']
    g=list(report['models'].values())[-1]
    *tests, pooled = swap()
    result=[f"{z['n']:,}",str(z['answers']),str(z['answers']//4),
            f"{z['bad']}/{z['graded']}={z['bad']/z['graded']:.2%}",
            f"{z['wrong']}/{z['wrong_n']}={z['wrong']/z['wrong_n']:.2%}",
            f"{z['wide']}/{z['answers']}={z['wide']/z['answers']:.2%}",
            f"{sum(len(m['rows'])*len(m['stats']) for m in report['models'].values()):,}",
            f"{g['robust'][0]['solution']['z']:.1%}",
            f"{min(g['single']):.0%}–{max(g['single']):.0%}",
            f"{sum(x['n'] for r in tests for x in r['table'] if x['domain']=='ALL' and x['position']):,}"]
    rows = [x for x in pooled['table'] if x['domain']=='ALL']
    result.append(' → '.join(f"{x['error_rate']:.2%}" for x in rows[1:5]))
    result.extend([f"{rows[0]['error_rate']:.2%}", f"{rows[5]['error_rate']:.2%}",
                   f"{rows[5]['fake_given_error']:.2%}"])
    for r in tests:
        total = next(x for x in r['table'] if x['domain']=='ALL' and x['level']=='L1' and not x['position'])
        if total['fake_given_error'] != 1:
            result.append(f"{total['fake_given_error']:.2%}")
        for level in ('L0','L1'):
            sub=[x for x in r['table'] if x['domain']=='ALL' and x['level']==level and x['position']]
            result.append(' → '.join(f"{x['error_rate']:.0%}" for x in sub))
            count = sum(t['significant'] for t in r['tests'] if t['metric']=='error' and t['level']==level)
            if count:
                result.append(f'{count}/6')
    return result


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
    u = report['l4_unanimous']
    agreement = [f"{u[k]}/{u['n']}" for k in ('correct_status','page')]
    required = agreement + claims(report,data) + tables(report,data) + rotation() + external_checks()
    text = read(HERE/'FULL_MANUSCRIPT_V2.md')
    fingerprint = '739614ac17220a4596905dd0c589ac1f2d0c53524bda943a2f8d9e5d91e33ebd'
    check(text,required,fingerprint)
    for old,new in [('39.11%','39.12%'),('29.0%','29.1%'),('88%','89%'),('2,935','2,936'),('96.50%','95.50%'),('25.06%','25.60%'),('364/399','365/399'),('92% → 66%', '91% → 66%'),('98.87%', '98.88%')]:
        assert old in text
        try:
            check(text.replace(old,new,1),required,fingerprint)
        except AssertionError:
            continue
        raise AssertionError('missed mutation '+old)
    kit = read(HERE/'reviewer_defense_kit/reviewer2_stress_test_and_rebuttal_kit.md').split('## 11.')[1]
    check(kit, shared(report,data)+['16/16','W030','270/L3/screen'], 'ac9a550cd059e05970a19f2cac2bae46b88cedc67bd056dadae4e4a11aef8f1a', HERE/'reviewer_defense_kit')
    print('PASS V1',V1,'; snapshot + seven batches; all tables; kit; 9/9 mutations rejected')


if __name__ == '__main__':
    main()

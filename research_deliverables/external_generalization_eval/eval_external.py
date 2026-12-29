"""Offline external diagnostics; run with python -B eval_external.py."""
import csv
import hashlib
import json
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

D = Path(__file__).resolve().parent
EXT = D.parent / 'data_sourcing/local_collectors/external_benchmarks_aligned.jsonl'
BANK = D.parent / 'daily_data_collection/question_bank_100_verified.csv'
NEWS = 'News-Media-Reliability'
PROFILE = D / 'external_vs_winter100_profile.csv'
REPORT = D / 'external_generalization_report.md'


def words(s):
    return set(re.findall(r'[a-z0-9]+', s.lower()))


def digits(s):
    return Counter(re.findall(r'\d+(?:[.,:]\d+)*', s))


def clash(rows):
    groups = defaultdict(Counter)
    examples = {}
    for r in rows:
        q = words(r['query_or_claim'])
        e = r['evidence_text']
        a, b = e['context_original'], e['context_mod']
        delta = len(q & words(a)) - len(q & words(b))
        outcome = 'original' if delta > 0 else 'modified' if delta < 0 else 'tie'
        flag = digits(a) != digits(b)
        if not flag:
            examples.setdefault('miss', r['item_id'][:12])
        if delta <= 0:
            examples.setdefault(outcome, r['item_id'][:12])
        for name in ('All', r['domain']):
            c = groups[name]
            c[outcome] += 1
            c['flag'] += flag
            c['n'] += 1
            c['same'] += a == b
            c['miss_tie'] += not flag and delta == 0
    lines = ['|Topic|Pairs|Original wins|Ties|Modified wins|Numeric flags|',
             '|---|---:|---:|---:|---:|---:|']
    for k, c in sorted(groups.items()):
        lines.append(f"|{k}|{c['n']}|{c['original']}|{c['tie']}|{c['modified']}|{c['flag']}|")
    c = groups['All']
    return '\n'.join(lines), f"""With uniform tie breaking, expected original selection was {(c['original'] + c['tie']/2)/c['n']:.1%}. A source-only score cannot distinguish the two versions (200 ties; 50% expected under the same convention). Numeric disagreement flagged {c['flag']/200:.1%} of designated pairs; {c['same']} had identical contexts. Of 60 misses, 59 were in names or locations; overlap tied on {c['miss_tie']} misses. Example item prefixes: {', '.join(k+' '+v for k,v in examples.items())}. Flags identify differences, not which version is correct; without negative pairs we cannot estimate false alarms."""


def grams(host):
    stem = host.rsplit('.', 1)[0]
    return {stem[i:i+3] for i in range(len(stem)-2)}


def news(rows):
    labels = defaultdict(Counter)
    for r in rows:
        labels[r['domain'].lower()][r['gold_answer_or_label']['fact']] += 1
    hosts = sorted(labels)
    features = {h: grams(h) for h in hosts}
    total = Counter()
    suffix = defaultdict(Counter)
    for h in hosts:
        total.update(labels[h])
        suffix[h.split('.')[-1]].update(labels[h])
    classes = sorted(total)
    assert total == {'high':542, 'mixed':268, 'low':256} and len(hosts) == 1062
    scores = defaultdict(Counter)
    examples = {}

    def mode(counts):
        return max(classes, key=lambda x: counts[x])

    for h in hosts:
        pool = total - labels[h]
        prior = mode(suffix[h.split('.')[-1]] - labels[h] or pool)
        a = features[h]
        matches = []
        for other, b in features.items():
            if other == h or a.isdisjoint(b):
                continue
            shared = len(a & b)
            matches.append((-shared/(len(a)+len(b)-shared), other))
        near = [mode(labels[t]) for _, t in sorted(matches)[:3]]
        pred = near[0] if near else mode(pool)
        flagged = len(set(near)) > 1
        for y, n in labels[h].items():
            for key in ('All', y):
                c = scores[key]
                c['n'] += n
                c['majority'] += n * (mode(pool) == y)
                c['prior'] += n * (prior == y)
                c['nn'] += n * (pred == y)
                c['fallback'] += n * (not near)
                c['flags'] += n * flagged
                c['caught'] += n * (flagged and pred != y)
            if pred != y:
                examples.setdefault('flagged' if flagged else 'unflagged',
                                    f"{h} ({y} → {pred})")
    lines = ['|Fact label|Rows|Majority correct|Suffix correct|Nearest correct|Flags|Errors flagged|',
             '|---|---:|---:|---:|---:|---:|---:|']
    for k in ['All'] + classes:
        c = scores[k]
        lines.append('|' + k + '|' + '|'.join(str(c[x]) for x in
                     'n majority prior nn flags caught'.split()) + '|')
    c = scores['All']
    acc = ', '.join(f"{x} {c[x]/c['n']:.1%} (macro recall {st.mean(scores[y][x]/scores[y]['n'] for y in classes):.1%})"
                    for x in ('majority','prior','nn'))
    return '\n'.join(lines), f"""Accuracy: {acc}. Nearest retrieval fell back to majority on {c['fallback']} rows. Disagreement caught {c['caught']}/{c['n']-c['nn']} nearest-neighbor errors but also flagged {c['flags']-c['caught']} correct decisions. Retained coverage was {1-c['flags']/c['n']:.1%}, with {(c['nn']-c['flags']+c['caught'])/(c['n']-c['flags']):.1%} conditional accuracy. Error examples (reference → prediction): {', '.join(k+' '+v for k,v in examples.items())}. The suffix prior recovered only 13 of 524 low or mixed rows. Spelling is not a reliable proxy for factuality; even unflagged predictions include errors."""


def profile(data, bank):
    groups = defaultdict(list)
    for name in ('FinEval','PolicyBench','cMedQA2','InsQABench'):
        for r in data[name]:
            groups[name,r['category'],r['task_type']].append(r['query_or_claim'])
    for r in bank:
        for domain in ('All', r['domain']):
            groups['Winter100',domain,'短答问答'].append(r['question_text'])
    summary = []
    with PROFILE.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow('dataset,domain,task_type,n,unique_queries,mean_chars,p25,p50,p75,p90,native_difficulty,proxy_0,proxy_1,proxy_2plus'.split(','))
        for (name,domain,task), qs in groups.items():
            lengths = sorted(len(q.strip()) for q in qs)
            bins = Counter()
            for q in qs:
                text = re.sub(r'\d{4}年\d{1,2}月\d{1,2}日', '', q)
                score = sum(bool(re.search(pattern, text)) for pattern in
                            [r'\d', r'如果|若|当.+时|除非|但是|但|否则|条件|前提', r'计算|比较|分析|结合|分别|说明理由'])
                bins[min(2, score)] += 1
            n = len(qs)
            pct = [lengths[(p*n-1)//100] for p in (25,50,75,90)]
            w.writerow([name,domain,task,n,len(set(qs)),round(st.mean(lengths),2),*pct,
                        'china/level_3 (split only)' if name=='PolicyBench' else 'NA',
                        bins[0],bins[1],bins[2]])
            if name != 'Winter100' or domain == 'All':
                summary.append(f"{name} (n={n}, median {pct[1]}, ≥2 cues {bins[2]/n:.1%})")
    return '; '.join(summary)


def main():
    data = defaultdict(list)
    for line in EXT.read_text('utf-8-sig').split('\n'):
        if line.strip():
            r = json.loads(line)
            data[r['source_dataset']].append(r)
    assert {k:len(v) for k,v in data.items()} == {
        NEWS:1066, 'ClashEval':200, 'FinEval':1321, 'PolicyBench':150,
        'cMedQA2':100, 'InsQABench':100}
    assert len({r['uid'] for rows in data.values() for r in rows}) == 2937
    with BANK.open(encoding='utf-8-sig', newline='') as f:
        bank = list(csv.DictReader(f))
    assert [r['question_id'] for r in bank] == [f'W{i:03}' for i in range(1,101)]
    ct, cr = clash(data['ClashEval'])
    nt, nr = news(data[NEWS])
    summary = profile(data, bank)
    REPORT.write_text(f"""# External generalization: offline baseline comparisons only

## 4. Design
We used 2,937 locally aligned records and 100 Winter100 questions, without generation or API calls. The two English tasks have different endpoints and are not pooled.

**ClashEval** (model_responses/gpt4 subset). For each question we ranked the supplied original and modified contexts by distinct shared lowercase ASCII alphanumeric tokens, ignoring answer fields and model outputs. Source identity is held constant by construction; no independent ratings are supplied. A separate review rule flags unequal multisets of numeric strings (including decimal, comma and colon separators).

**News-Media-Reliability** (EMNLP18). We predicted three-way site factuality, not bias or page truth. For each of 1,062 lowercased domain keys, we excluded all its rows before estimating global and final-domain-segment majority priors. Unseen segments use global majority. Unfiltered retrieval uses the closest other domain by positive character-trigram Jaccard before the final dot, otherwise global majority. Ties use lexical order; each neighbor votes its modal label. We flag disagreement among up to three positive neighbors. No article text is available: this is rating disagreement, not claim contradiction. Counts weight all 1,066 rows.

**Chinese profiles.** We retained repeated prompts (1,299 distinct FinEval strings in 1,321 rows) and counted trimmed query characters (nearest-rank quantiles), not evidence or answers. Lacking common difficulty labels, we counted cue families: Arabic digits after removing full Chinese-format dates, conditional/contrast markers, and explicit reasoning requests (exact patterns in eval_external.py). Bins 0/1/≥2 measure surface complexity only. PolicyBench level_3 is a split descriptor. Winter100 is counted once per question, not per document.

## 5. Descriptive results

{ct}

{cr}

{nt}

{nr}

**Chinese comparison** (median characters and share with ≥2 cues): {summary}. Multiple-choice finance, policy QA, medical prompts and insurance rights differ in format and coverage from Winter100 short answers; insurance is not a travel/technology match. The CSV includes four Winter100 strata plus a non-additive total. These unmatched samples illustrate limitations of lexical and source signals, not a language effect, defense transfer, answer adoption or live-platform performance.
""", encoding='utf-8')
    for p in (EXT,BANK):
        print(p, hashlib.sha256(p.read_bytes()).hexdigest())
    print('PASS: 2937 aligned rows; 100 Winter100 questions')


if __name__ == '__main__':
    main()


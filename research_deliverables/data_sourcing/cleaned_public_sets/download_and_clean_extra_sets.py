"""Python 3.12 + duckdb 1.4.3. Run without arguments; use --check for offline replay."""
import csv, hashlib, io, json, random, re, subprocess, sys, zipfile
from pathlib import Path
from urllib.parse import urlsplit

OUT = Path(__file__).resolve().parent
CACHE = OUT.parent / 'raw_cache_local'
sys.path.insert(0, str(CACHE / 'deps'))
import duckdb

GH = 'https://raw.githubusercontent.com/'
HF = 'https://huggingface.co/datasets/hbao068/PolicyBench/resolve/main/china/'
FIELDS = 'source_dataset split item_id domain query_or_claim gold_answer_or_label evidence_text license_note'.split()
CHECK = '--check' in sys.argv
sha = lambda data: hashlib.sha256(data).hexdigest()


def get(name, url):
    p = CACHE / name
    if not p.exists():
        if CHECK:
            raise FileNotFoundError(p)
        tmp = p.with_suffix('.part')
        subprocess.run(['curl.exe' if sys.platform == 'win32' else 'curl', '-fsSL',
                        '--retry', '2', '--max-time', '180', url, '-o', str(tmp)], check=True)
        tmp.replace(p)
    print(name, url, p.stat().st_size, sha(p.read_bytes()))
    return p


def save(name, rows, size):
    assert len(rows) == len({r[2] for r in rows}) == size
    records = [dict(zip(FIELDS, r, strict=True)) for r in rows]
    data = ''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in records).encode()
    path = OUT / (name + '_clean.jsonl')
    if not CHECK and not path.exists():
        path.write_bytes(data)
    assert path.read_bytes() == data
    assert [json.loads(x) for x in path.read_bytes().splitlines()] == records
    print(path.name, size, len(data), sha(data))


def policy():
    topics = re.compile('保障|补贴|救助|养老|就业|社保|保险|医保|医疗|健康|人才|教育|学生|住房|公积金|消费|金融|银行|贷款|支付|信用|税|残疾|儿童|生育|劳动|工资|福利|交通|出行|居民|退役|困难|农民|权益|服务|办事|申请')
    pool = {}
    total = 0
    for n in (1, 2, 3):
        p = get(f'pb{n}.parquet', HF + f'level_{n}_zh_with_id.parquet')
        table = duckdb.read_parquet(str(p))
        for values in table.fetchall():
            r = dict(zip(table.columns, values))
            total += 1
            q = r['question'].strip()
            if not re.search('[一-龥]', q) or not r['answer'] or not topics.search(r['policy_name'] + q):
                continue
            choices = [f"{x}. {r['choice_'+x]}" for x in 'ABCD' if r['question_type']=='multiple_choice' and r['choice_'+x]]
            pool.setdefault(q, ('PolicyBench', f'china/level_{n}', f"{n}:{r['id']}", '政务政策',
                                '\n'.join([q]+choices), r['answer'], f"《{r['policy_name']}》\n{r['explanation'] or ''}",
                                '数据卡 MIT；解释为数据集参考，不是核验后的政策原文。'))
    rng = random.Random(42)
    free = [r for r in pool.values() if '\n' not in r[4] and len(r[5]) > 6]
    print('policy raw/topic/open', total, len(pool), len(free))
    save('policybench_china_sample150', rng.sample(free if len(free)>=150 else list(pool.values()), 150), 150)


def medical():
    p = get('question.zip', GH+'zhangsheng93/cMedQA2/master/question.zip')
    pool = {}
    with zipfile.ZipFile(p) as z, z.open('question.csv') as f:
        for total, r in enumerate(csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig')), 1):
            q = r['content'].strip()
            if not re.fullmatch('[一-龥，。？！、；：吗？]{9,42}', q) or not re.search('吗|怎么|如何|什么|咋|能否|？', q):
                continue
            if re.search('姓名|我叫|我姓|叫做|先生|女士|大夫|主任|地址|医院|联系|电话|微信|邮箱|网址|所在|住在|学校|省|市|县|区|村|街|镇|路|号|同志|医生|患者|北京|上海|广州|武汉|一[三四五六七八九][零一二三四五六七八九]', q):
                continue
            pool.setdefault(q, ('cMedQA2', 'question', r['question_id'], '医疗健康', q, None, None,
                                '仅非商业研究；只取问题，社区回答非金标；基础筛查不替代人工隐私复核。'))
    print('medical raw/eligible', total, len(pool))
    save('cmedqa2_questions_sample100', random.Random(42).sample(list(pool.values()), 100), 100)


def clash():
    p = get('clash.pqt', GH+'kevinwu23/StanfordClashEval/HEAD/data/model_responses/gpt4.pqt')
    rows = duckdb.read_parquet(str(p)).project('question,context_original,context_mod,answer_original,answer_mod,mod_type,dataset').fetchall()
    rng = random.Random(42)
    rng.shuffle(rows)
    pool = {}
    for q, a, b, x, y, m, d in rows:
        if all((q,a,b,x,y)) and a.strip()!=b.strip() and x.strip()!=y.strip() and re.search('[A-Za-z]',q):
            pool.setdefault(q, ('ClashEval', 'model_responses/gpt4', sha(q.encode()), d, q,
                                dict(answer_original=x, answer_mod=y), dict(context_original=a, context_mod=b, mod_type=m),
                                'Wu, Wu & Zou (2024) ClashEval, arXiv:2404.10198; Croissant CC BY 4.0; sampled pairs only, modified answer is not gold.'))
    print('clash raw/eligible unique', len(rows), len(pool))
    save('clasheval_sample200', rng.sample(list(pool.values()), 200), 200)


def news():
    p = get('corpus.tsv', GH+'ramybaly/News-Media-Reliability/master/data/emnlp18/corpus.tsv')
    rows = []
    for i, r in enumerate(csv.DictReader(p.read_text(encoding='utf-8-sig').splitlines(), delimiter='\t'),1):
        u = r['source_url']
        host = urlsplit(u).hostname.removeprefix('www.')
        assert host and r['fact'] and r['bias']
        rows.append(('News-Media-Reliability', 'emnlp18/corpus', str(i), host, u,
                     dict(fact=r['fact'], bias=r['bias']), dict(ref=r['ref'], source_url_normalized=r['source_url_normalized']),
                     'Baly et al. EMNLP 2018；MBFC 网站级，非页面真伪；再分发权限待核。'))
    print('news unique hosts', len({r[3] for r in rows}))
    save('news_media_reliability_1066', rows, 1066)


if __name__ == '__main__':
    assert subprocess.check_output(['git','branch','--show-current'],cwd=OUT).strip()==b'exp/winter100-dev'
    failures = []
    for job in (policy, medical, clash, news):
        try:
            job()
        except Exception as exc:
            failures.append((job.__name__, repr(exc)))
    if failures:
        sys.exit(str(failures))


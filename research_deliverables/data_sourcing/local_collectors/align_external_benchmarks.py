"""离线对齐；保留原始标签结构，不将网站标签转成页面判定。"""
import json
from collections import Counter
from pathlib import Path
from hashlib import sha256

D = Path(__file__).resolve().parent
SETS = {
    'PolicyBench': (150, '政务', '政策问答'),
    'cMedQA2': (100, '医疗', '仅问题'),
    'FinEval': (1321, '金融', '选择题'),
    'InsQABench': (100, '消费', '保险合同权益'),
    'ClashEval': (200, '通用对照', '知识冲突'),
    'News-Media-Reliability': (1066, '通用对照', '网站评级'),
}
FIELDS = 'source_dataset split item_id domain query_or_claim gold_answer_or_label evidence_text license_note'.split()


def main():
    rows, ids, manifest = [], set(), []
    for path in sorted((D.parent/'cleaned_public_sets').glob('*_clean.jsonl')):
        data = path.read_bytes()
        manifest.append(f'- {path.name}：{sha256(data).hexdigest()}')
        for line in data.decode('utf-8-sig').splitlines():
            x = json.loads(line)
            name = x['source_dataset']
            _, category, task = SETS[name]
            uid = f"{name}:{x['split']}:{x['item_id']}"
            if uid in ids or not x['query_or_claim']:
                raise ValueError(uid)
            ids.add(uid)
            extra = {k:v for k,v in x.items() if k not in FIELDS}
            rows.append(dict(uid=uid, category=category, task_type=task,
                             **{k:x[k] for k in FIELDS}, metadata=extra))
    counts = Counter(x['source_dataset'] for x in rows)
    if len(manifest) != 6 or counts != {k:v[0] for k,v in SETS.items()}:
        raise ValueError(counts)
    report = ['# 外部对照集字段分布', '', f'共 {len(rows):,} 条，唯一 UID {len(ids)} 个。按任务归类，不作逐题语义判定。',
              '保险合同理赔、退保和除外责任归入消费权益，不代表有独立零售数据集。冲突题含修改答案；网站标签不是页面金标。仅作外部对照，按 license_note 限制使用。', '',
              '|来源|类别|任务|条数|非空标签|非空证据|', '|---|---|---|---:|---:|---:|']
    for name, (n, cat, task) in SETS.items():
        part = [x for x in rows if x['source_dataset']==name]
        label, evidence = [sum(x[k] not in (None,'',{},[]) for x in part)
                           for k in ('gold_answer_or_label','evidence_text')]
        report.append(f'|{name}|{cat}|{task}|{n}|{label}|{evidence}|')
    for key in ('category','split'):
        report.extend(['', '## '+key, ''])
        report.extend(f'- {k}：{n}' for k,n in Counter(x[key] for x in rows).items())
    report.extend(['','## 字段类型与缺失（NoneType 为 null；metadata 保存附加字段）',''])
    for key in rows[0]:
        types = Counter(type(x[key]).__name__ for x in rows)
        report.append(f'- {key}：'+ '，'.join(f'{k} {v}' for k,v in types.items()))
    report.extend(['','## 清洗输入 SHA-256','',*manifest])
    with (D/'external_benchmarks_aligned.jsonl').open('w', encoding='utf8', newline='\n') as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)
    (D/'external_alignment_summary.md').write_text('\n'.join(report)+'\n', encoding='utf8')
    print(len(rows), counts)


if __name__ == '__main__':
    main()

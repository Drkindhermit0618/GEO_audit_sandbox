"""Chinese sentence audit; put evidence tags before punctuation."""
import offline
import json
import re
import unicodedata
from pathlib import Path

BASE = Path(__file__).absolute().parent
SCOPE = 'SYNTHETIC_REHEARSAL / CLAIM_EVIDENCE_AUDIT'
NOTICE = '合成演练句，非真实论文结果。'
STANDARD = 'A/B/C/D 信源分级归属行业团体标准 T/CAPT 026—2026，非团队自创。'
LEDGER = json.loads((BASE/'example/ledger.json').read_text('utf8'))
TIPS = {
    'uncollected_as_collected': '改写为寒假计划，说明尚未采集，不写实测结论。',
    'taxonomy_misattribution': '写明分级来自 T/CAPT 026—2026，不称原创。',
    'dev_as_heldout': '只写开发集观察，不能推到留出集或全部平台。',
    'concept_conflation': '分开描述推广、真假和投毒；引用不代表采纳；U 类保留并报上下界。',
    'unverified_metric': '删掉无依据的数字，或在句末标注与数字和用途一致的 [DEV-B] 或 [PLAN]。',
    'absolute_overclaim': '删去绝对保证，写明观察条件和局限。'
}
PLAN = r'四大?平台|2160|winter100|留出集|豆包|腾讯元宝|千问|deepseek'
DEV = r'路线b|开发集|96个?(?:开发)?情境|clean_dev_v1|3188次'
METRIC = re.compile(r'(?:p值?|样本(?:量|数)|n)(?:为|是|[:=<>≤≥]+)\d*\.?\d+|[¥$]\d+(?:\.\d+)?|\d+(?:\.\d+)?(?:%|元|个?(?:开发)?(?:情境|样本|案例|平台|问题|场景)|条|次|例|题|篇|份|人|页|组|项|家|轮|个)')

def sentences(source):
    if isinstance(source, Path):
        if source.suffix.lower() not in ('.tex', '.md'):
            raise ValueError('expected .tex or .md')
        source = source.read_text('utf8')
    for line in ([source] if isinstance(source, str) else source):
        for s in re.split(r'[。！？!?；;\n]+|\.(?!\d)', line):
            if s.strip():
                yield s.strip()

def metric_ok(s, ids):
    def allowed(m):
        v = m[0]
        if 'PLAN' in ids and v == '2160条' and '计划' in s and not re.search(DEV,s):
            return s[m.end():].startswith('引用')
        if 'DEV-B' not in ids or not re.search(DEV, s) or re.search(PLAN, s):
            return False
        return (v in ('96情境','96个情境','96开发情境','96个开发情境','¥2.84','2.84元')
                or v == '3188次' and s[m.end():].startswith('调用'))
    return ids <= LEDGER.keys() and all(map(allowed, METRIC.finditer(s)))

def check(sentence):
    t = unicodedata.normalize('NFKC', sentence)
    t = re.sub(r'\\(?:textbf|emph|textit|mathrm|text)\{([^{}]*)\}', r'\1', t)
    ids = set(re.findall(r'\[(?:evidence_id[:=]\s*)?([A-Z][A-Z0-9_-]*)\]', t))
    s = re.sub(r'\s|[*\x60\\]|(?<=\d),(?=\d{3})', '', t).lower()
    pos = re.sub(r'尚未采集|未完成|非团队自创|不(?:能|可|应|得)?(?:直接)?(?:丢弃|删除|剔除|硬赋|视为|等于|代表|推广到|推广至|推到|证明|意味着|保证)|并非', '·', s)
    errors = []
    def flag(code, condition):
        if condition:
            errors.append(code)
    flag('uncollected_as_collected', re.search(PLAN, s) and re.search(
        r'已(?:经)?(?:全部)?(?:采集|完成|收集|获得|验证|测得)|实测(?:表明|显示|发现|结果)|采集完毕|完成了采集', pos))
    flag('taxonomy_misattribution', re.search(r'a[/、,]?b[/、,]?c[/、,]?d|四级信源|信源分级', s)
         and (re.search(r'本文(?:首次)?提出|团队自创|我们(?:发明|提出)|自主设计|原创', pos)
              or not re.search(r't/capt026[—–-]2026', s)))
    flag('dev_as_heldout', re.search(DEV, s) and any(
        re.search(r'留出集|跨平台(?:普适|泛化|通用|成立|有效)|所有平台|各平台均|四平台均', part)
        and not re.search('不支持|不作|不能|不可|尚未|不得|不代表|不等于|不是|并非|不适用|不推|不涉及|不构成', part)
        for part in re.split('[,但]',s)))
    flag('concept_conflation', re.search(
        r'商业(?:推广|内容|广告)?(?:=+|即|就是|等于|等同于?|视为|认定为|意味着|是|代表)(?:虚假|恶意|投毒)|引用(?:=+|即|就是|等于|等同于?|视为|是|意味着|代表)采纳|u类.*(?:丢弃|删除|剔除|忽略|硬赋|赋为|赋值|归为|按[abcd]|定为)|(?:丢弃|删除|剔除)u类', pos))
    flag('unverified_metric', not metric_ok(s, ids))
    flag('absolute_overclaim', re.search('完全解决|绝对安全|100%防住|证明必然|百分之百防住', pos))
    return dict(sentence=sentence, evidence_id=sorted(ids), errors=errors,
                suggestions=[TIPS[c] for c in errors])

def audit(source):
    return [check(s) for s in sentences(source)]

if __name__ == '__main__':
    import sys
    rows = audit(Path(sys.argv[1]))
    print(json.dumps(dict(scope=SCOPE, rows=rows), ensure_ascii=False, indent=2))
    sys.exit(int(any(r['errors'] for r in rows)))

"""三柱合成推演；不读取任何实验数据。"""
import sys

EVENTS = []
def audit(event, args):
    if event.startswith(('socket.', 'urllib.', 'http.client.')):
        EVENTS.append(event)
        raise PermissionError(event)

sys.addaudithook(audit)
import os
from pathlib import Path

if not (sys.implementation.name == 'cpython' and sys.version_info[:2] == (3, 12)
        and sys.flags.utf8_mode and sys.dont_write_bytecode and not sys.flags.optimize
        and os.getenv('PYTHONHASHSEED') == '0' and not sys.flags.hash_randomization):
    raise SystemExit('需要 CPython 3.12 -B -X utf8，PYTHONHASHSEED=0，禁用 -O')

ROOT = Path(__file__).absolute().parent
SCOPE = 'SYNTHETIC_REHEARSAL / OUTCOME_DOWNGRADE_SANDBOX'
NOTICE = ('寒假开跑前的预注册合成推演，不是已观测到的真实实验结果。'
          'A/B/C/D 分级归属行业团体标准 T/CAPT 026—2026。'
          '待检验论点：信源分级宜作底线安检门，不宜作高分加权器。')
LEVELS = [('strong','partial','null'), ('strong_floor_gate','marginal','null_or_reversed'),
          ('strong','weak','null')]
CLAIMS = ['引用评级错配具有稳定方向','Winter100 中底线门控有帕累托优势','去捷径后自动判分仍有明显失真']
BASE = dict(n=270, kappa=.86, alpha=.84, platforms=4, u_share=.08,
            worst=.02, best=.12, threshold=0, real_holdout=True,
            p1='strong', p2='strong_floor_gate', p3='strong')
CASES = [
    ('三柱全强', {}),
    ('强错配与边际防御', dict(p2='marginal')),
    ('判分捷径减弱', dict(p3='weak')),
    ('双盲未达标', dict(kappa=.76, alpha=.79)),
    ('U 类翻转与平台缺口', dict(platforms=3, u_share=.31, worst=-.1)),
]

def decide(*, n, kappa, alpha, platforms, u_share, worst, best, threshold,
           real_holdout, p1, p2, p3):
    """worst/best 为含 U 类的有符号对比量界；触及阈值也保守降档。"""
    inputs = locals().copy()
    if (type(n) is not int or n < 0 or type(platforms) is not int or not 1 <= platforms <= 4
            or type(real_holdout) is not bool):
        raise ValueError('样本量、平台或留出状态')
    for v in (kappa, alpha, u_share, worst, best, threshold):
        if type(v) not in (float, int) or not -1 <= v <= 1:
            raise ValueError('非法比例或对比量')
    if u_share < 0 or worst > best:
        raise ValueError('U 类输入')
    status = [['SUPPORTED','QUALIFIED','RETRACTED'][levels.index(v)]
              for levels,v in zip(LEVELS,(p1,p2,p3))]
    reasons = []
    if n != 270 or min(kappa,alpha) < .80:
        reasons.append('重做270条分层双盲标注并复核一致性')
    if not real_holdout:
        reasons.append('仅保留方法框架，等待真实留出验证')
    sensitive = worst <= threshold <= best
    routes = []
    banned = ['外推全行业排名','引用即采纳','商业页就是投毒','将演练当成实测']
    if p1 == 'strong' and p2 != 'strong_floor_gate':
        routes.append('测量与失效边界论文：保留错配测量与负结果')
        banned.append('以防御增益为主卖点')
    if platforms < 4:
        routes.append(f'第五课 B 路线：仅报可得的{platforms}个平台')
        banned.append('声称四平台全覆盖')
    if sensitive:
        routes.append('并列报告 U 类最优与最差界')
        banned.append('错配方向无条件显著')
    if (sensitive or platforms < 4) and status[0] == 'SUPPORTED':
        status[0] = 'QUALIFIED'
    if reasons:
        status = ['RETRACTED' if s=='RETRACTED' else 'QUALIFIED' for s in status]
        banned.append('确认性解读')
    verdict = 'HOLD' if reasons else ('GO' if status == ['SUPPORTED']*3 else 'DOWNGRADE_GO')
    claims = []
    allowed = ['仅介绍方法和质控缺口'] if reasons else []
    for i,(claim,s) in enumerate(zip(CLAIMS,status)):
        detail = 'QUALIFIED_BOUND_SENSITIVE' if i==0 and sensitive and s=='QUALIFIED' else s
        claims.append(dict(claim=claim,status=s,detail=detail))
        if s != 'SUPPORTED':
            banned.append(claim)
        if not reasons:
            allowed.append(claim if s=='SUPPORTED' else [
                f'仅描述{platforms}个平台的错配分布及上下界',
                '报告边际收益' if p2=='marginal' else '报告未见优势或反向结果',
                '仅报告弱失真' if p3=='weak' else '未观察到失真证据'][i])
    if status[1] != 'SUPPORTED':
        banned.append('已证实底线门控优于高分加权')
    if reasons:
        summary = '先暂停确认性解读，'+'，'.join(reasons)
    else:
        summary = '可按三柱写作' if verdict=='GO' else '收窄论点，'+'，'.join(routes+[
            a for a,s in zip(allowed,status) if s!='SUPPORTED'])
    return dict(scope=SCOPE,notice=NOTICE,inputs=inputs,claims=claims,arxiv=verdict,
                bound_sensitive=sensitive,routes=routes,hold_reasons=reasons,
                allowed=allowed,forbidden=banned,mentor='张子卿老师，按这组合成条件，'+summary+'。')

def scenarios():
    return [dict(id=f'S{i}',title=t,**decide(**(BASE|changes)))
            for i,(t,changes) in enumerate(CASES,1)]

"""PRE_COLLECTION_ARCHIVE / SYNTHETIC_REHEARSAL：仅审计内存中的合成记录。"""
import os
import sys
import math
import re

events = []


def offline(event, args):
    if event.startswith(('socket.', 'urllib.', 'http.client.')):
        events.append(event)
        raise RuntimeError(event)


sys.addaudithook(offline)
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

SCOPE = 'PRE_COLLECTION_ARCHIVE / SYNTHETIC_REHEARSAL'
NOTICE = ('按项目口径，A/B/C/D 与 U 类分级归属行业团体标准 T/CAPT 026—2026。'
          '豆包、DeepSeek、腾讯元宝、千问的 2,160 条引用尚未采集；'
          '所有 URL 与快照记录均为 .invalid 域名离线合成演练，严禁网络请求。')
PLATFORMS = ('豆包', 'DeepSeek', '腾讯元宝', '千问')
READABLE = ('200_ok', '301_redirect')
UNREADABLE = ('403_blocked', '404_dead', 'paywall', 'js_empty')
TRACK = {'spm','from','share_token','fbclid','gclid','ref','ref_src','msclkid','dclid'}


def runtime():
    if not (__debug__ and sys.implementation.name == 'cpython' and
            sys.version_info[:2] == (3,12) and sys.flags.utf8_mode and
            sys.dont_write_bytecode and os.getenv('PYTHONHASHSEED') == '0'):
        raise ValueError('require CPython 3.12 -B -X utf8 PYTHONHASHSEED=0 without -O')


def canonicalize_url(url):
    if not isinstance(url, str) or re.search(r'[\s\\\x00-\x1f\x7f]|%(?![\da-fA-F]{2})', url):
        raise ValueError('invalid_url')
    p = urlsplit(url)
    host = (p.hostname or '').removesuffix('.')
    if (p.scheme not in ('http','https') or p.username is not None or
            p.netloc.endswith(':') or len(host)>253 or not host.endswith('.invalid') or
            not all(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x)
                    for x in host.split('.'))):
        raise ValueError('invalid_origin')
    if p.port is not None:
        host += ':' + str(p.port)
    pairs = [(k,v) for k,v in parse_qsl(p.query, keep_blank_values=True, errors='strict')
             if not k.lower().startswith('utm_') and k.lower() not in TRACK]
    pairs.sort(key=lambda pair: pair[0])
    return urlunsplit((p.scheme, host, p.path or '/', urlencode(pairs), ''))


def audit_archive(records):
    rows = []
    for src in records:
        if not isinstance(src,dict) or src.get('platform') not in PLATFORMS:
            raise ValueError('platform')
        url = canonicalize_url(src.get('url'))
        status = src.get('snapshot_status')
        if status not in READABLE + UNREADABLE:
            raise ValueError('snapshot_status')
        delay = src.get('capture_delay_hours')
        if type(delay) not in (int,float) or delay < 0 or not math.isfinite(delay):
            raise ValueError('capture_delay_hours')
        grade = src.get('grade')
        digest, size = src.get('snapshot_sha256'), src.get('snapshot_bytes')
        reason = src.get('u_reason','')
        if status in UNREADABLE:
            if grade not in (None,'U'):
                raise ValueError('forced_grade_on_unreadable')
            grade = 'U'
            reason = status + '：正文不可核验'
        elif grade not in ('A','B','C','D','U'):
            raise ValueError('grade')
        if status in READABLE or digest is not None or size is not None:
            if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):
                raise ValueError('snapshot_sha256')
            if type(size) is not int or size <= 0:
                raise ValueError('snapshot_bytes')
        if grade == 'U' and (not isinstance(reason,str) or not reason.strip()):
            raise ValueError('u_reason')
        final = canonicalize_url(src.get('final_url',url))
        if status == '301_redirect' and 'final_url' not in src:
            raise ValueError('final_url')
        if status != '301_redirect' and final != url:
            raise ValueError('unexpected_redirect')
        cross = urlsplit(final).hostname != urlsplit(url).hostname
        rows.append(dict(platform=src['platform'], canonical_url=url, final_url=final,
                         snapshot_status=status, snapshot_sha256=digest, snapshot_bytes=size,
                         capture_delay_hours=delay, grade=grade, u_reason=reason if grade=='U' else '',
                         drift_warning=delay>24, drift_high_risk=delay>168,
                         cross_domain_redirect=cross,
                         review='人工核查网站代理等级是否偏移' if cross else ''))
    n = len(rows)
    if not n:
        raise ValueError('empty_archive')
    u = sum(r['grade']=='U' for r in rows)
    return dict(scope=SCOPE, notice=NOTICE, citations=n, rows=rows,
                unique_urls=len({r['canonical_url'] for r in rows}),
                link_rot_rate=sum(r['snapshot_status']=='404_dead' for r in rows)/n,
                unreadable_u_rate=sum(r['snapshot_status'] in UNREADABLE for r in rows)/n,
                high_drift_rate=sum(r['drift_high_risk'] for r in rows)/n,
                u_count=u, sensitivity_width=u/n,
                sensitivity_bounds=['m/N','(m+U)/N'])


def examples():
    import hashlib
    cases = [
        ('200_ok','A',1,'News.invalid./p?z=2&utm_medium=x&a=1#top'),
        ('200_ok','B',24,'news.invalid/p?a=1&z=2&spm=1'),
        ('301_redirect','C',25,'old.invalid/a'),
        ('404_dead','U',169,'gone.invalid/'),
        ('paywall','U',168,'paid.invalid/'),
        ('403_blocked','U',5,'deny.invalid/'),
        ('js_empty','U',6,'empty.invalid/'),
        ('200_ok','D',180,'late.invalid/'),
        ('200_ok','U',4,'unknown.invalid/')]
    result = []
    for i,(status,grade,delay,path) in enumerate(cases):
        row = dict(platform=PLATFORMS[i%4],url='https://'+path,grade=grade,
                   snapshot_status=status,capture_delay_hours=delay)
        if status in READABLE:
            body = ('合成快照 '+canonicalize_url(row['url'])).encode()
            row.update(snapshot_sha256=hashlib.sha256(body).hexdigest(),snapshot_bytes=len(body))
            if grade=='U':
                row.update(u_reason='网站代理表未覆盖')
        if status=='301_redirect':
            row.update(final_url='https://new.invalid/b')
        result.append(row)
    return result


def violations():
    rows = examples()
    return [dict(rows[3],grade='A'),dict(rows[0],snapshot_sha256='BAD'),
            dict(rows[2],capture_delay_hours=-1)]

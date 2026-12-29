"""按 domain 左连接 review_120_domains_pack.csv。默认续跑；--offline 只校验输入。"""
import argparse
import csv
import hashlib
import re
import socket
import ssl
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urljoin, urldefrag, quote

sys.dont_write_bytecode = True
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[2]))
from collector import fetcher as cf

PACK = D.parent/'human_review_and_provenance/review_120_domains_pack.csv'
OUT = D/'domain_120_probe_results_v2.csv'
FIELDS = ('domain final_url normalized_final_domain http_status page_title is_reachable '
          'redirect_changed_domain fetched_at error_note tls_subject www_fallback dns_error '
          'redirect_chain content_sha256').split()
LAST = {}


def host(url):
    return (urlsplit(url).hostname or '').rstrip('.').lower()


def norm(url):
    return host(url).removeprefix('www.')


def pace(url):
    h = norm(url)
    time.sleep(max(0, max(LAST.get(h,0)+2, LAST.get('*',0)+.5)-time.monotonic()))
    LAST[h] = LAST['*'] = time.monotonic()


def connect(h, port, tls, timeout, legacy):
    ip = cf._public_addresses(h, None)[0]
    # collector 固定已验证 IP；兼容模式仅改变本次连接的 TLS 上下文。
    compat = legacy and h == 'jtys.sz.gov.cn' and tls
    conn = cf._PinnedConnection(h, port, ip, tls and not compat, timeout)
    try:
        conn.connect()
        if compat:
            ctx = ssl.create_default_context()
            ctx.set_ciphers('DEFAULT:@SECLEVEL=1')
            conn.sock = ctx.wrap_socket(conn.sock, server_hostname=h)
        return conn
    except BaseException:
        conn.close()
        raise


def get(url, result, timeout=12, browser=False, legacy=False):
    headers = {'User-Agent':cf.DEFAULT_USER_AGENT, 'Accept-Encoding':'identity'}
    if browser:
        headers.update({'Accept':'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                        'Accept-Language':'zh-CN,zh;q=0.9,en;q=0.7',
                        'Upgrade-Insecure-Requests':'1'})
    chain = []
    for hop in range(cf.MAX_REDIRECTS+1):
        cf.validate_public_url(url)
        p = urlsplit(url)
        tls = p.scheme == 'https'
        if p.port not in (None, 443 if tls else 80) or re.search(
                r'(?i)(?:^|[./_-])(login|signin|captcha|passport|sso)(?:[./?_-]|$)',url):
            raise ValueError('非标准端口或登录验证入口')
        h = host(url).encode('idna').decode()
        pace(url)
        result.update(final_url=url, http_status=None, tls_subject='')
        conn = connect(h, p.port or (443 if tls else 80), tls, timeout, legacy)
        try:
            if tls:
                subject = conn.sock.getpeercert().get('subject',())
                result['tls_subject'] = ', '.join(f'{k}={v}' for group in subject for k,v in group)
            target = quote((p.path or '/')+('?' + p.query if p.query else ''), safe="/%?:@-._~!$&'()*+,;=")
            conn.request('GET',target,headers=headers)
            with conn.getresponse() as resp:
                result['http_status'] = resp.status
                if resp.status in (301,302,303,307,308):
                    chain.append(f'{resp.status} {url}')
                    result['redirect_chain'] = ' -> '.join(chain)
                    loc = resp.getheader('Location')
                    if not loc or hop == cf.MAX_REDIRECTS:
                        raise ValueError('重定向异常')
                    url = urldefrag(urljoin(url,loc)).url
                    continue
                if resp.status != 200:
                    raise ValueError(f'HTTP {resp.status}')
                length = resp.length
                raw = resp.read(cf.MAX_RESPONSE_BYTES+1)
                if not raw or len(raw)>cf.MAX_RESPONSE_BYTES or length not in (None,len(raw)):
                    raise ValueError('空响应、超限或不完整')
                result['content_sha256'] = hashlib.sha256(raw).hexdigest()
                if raw.startswith(b'%PDF'):
                    import io
                    from pypdf import PdfReader
                    pdf = PdfReader(io.BytesIO(raw))
                    title = (pdf.metadata or {}).get('/Title') or ''
                    body = ' '.join(page.extract_text() or '' for page in pdf.pages[:5])
                else:
                    title,body = cf.extract_html_summary(raw, content_type_charset=resp.headers.get_content_charset())
                result['page_title'] = title[:200]
                if not body.strip() or re.search('验证码|安全验证|访问验证|Access Denied|Just a moment|人机验证|404 Not Found|页面不存在',title+' '+body[:100],re.I):
                    raise ValueError('空正文或疑似验证/错误页')
                return ' '.join(body.split())[:300]
        finally:
            conn.close()


def error(exc):
    return type(exc).__name__+': '+' '.join(str(exc).split())[:220]


def probe(domain):
    url = 'https://'+domain+'/'
    r = dict(domain=domain,final_url=url,www_fallback=False,error_note='')
    try:
        try:
            get(url,r)
        except socket.gaierror as e:
            if r.get('redirect_chain') or domain.startswith('www.'):
                raise
            r.update(www_fallback=True,dns_error=error(e))
            get('https://www.'+domain+'/',r)
    except Exception as e:
        r['error_note'] = error(e)
    final = norm(r['final_url'])
    r.update(normalized_final_domain=final,redirect_changed_domain=final!=norm(url),
             fetched_at=datetime.now(timezone.utc).isoformat(),is_reachable=not r['error_note'])
    for k,v in r.items():
        if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')):
            r[k] = "'"+v
    return r


def run(names, out):
    done = {}
    if out.exists():
        with out.open(encoding='utf-8-sig',newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != FIELDS:
                raise ValueError('检查点表头不符')
            for row in reader:
                key = row['domain']
                if key not in names or key in done or None in row or None in row.values():
                    raise ValueError('检查点域名或字段异常')
                done[key] = row
    for name in names:
        if name in done:
            continue
        done[name] = probe(name)
        tmp = out.with_suffix('.csv.tmp')
        with tmp.open('w',encoding='utf-8-sig',newline='') as f:
            w = csv.DictWriter(f,FIELDS)
            w.writeheader()
            w.writerows(done.values())
        tmp.replace(out)
        print(len(done), name, done[name]['error_note'] or 'OK',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    args = parser.parse_args()
    with PACK.open(encoding='utf-8-sig',newline='') as f:
        names = [r['domain'] for r in csv.DictReader(f)]
    if len(names)!=120 or len(set(names))!=120 or not all(re.fullmatch('[a-z0-9.-]+',d) for d in names):
        raise ValueError('review pack')
    print('120 unique domains; join key: domain')
    if not args.offline:
        run(names, OUT)

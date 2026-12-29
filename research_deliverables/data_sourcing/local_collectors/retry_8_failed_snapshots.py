"""默认重试 8 个唯一网址；--offline 仅检查任务。PDF 提取需 pypdf。"""
import argparse
import json
import ssl
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urldefrag, urlsplit

sys.dont_write_bytecode = True
from probe_120_domains_v2 import D, get, error, norm, host

SOURCE = D.parent/'public_web_snapshots/official_sources_100_snapshots.jsonl'
BROWSER = {'www.chinatax.gov.cn','gat.hubei.gov.cn'}


def jobs():
    groups = {}
    for line in SOURCE.read_text('utf-8-sig').splitlines():
        x = json.loads(line)
        if x['fetch_ok']:
            continue
        url = urldefrag(x['official_source_url']).url
        if host(url)=='www.caac.gov.cn' and x['http_status']==404:
            continue
        if host(url) not in BROWSER | {'www.nhsa.gov.cn','jtys.sz.gov.cn','www.nfra.gov.cn'}:
            raise ValueError(url)
        groups.setdefault(url,[]).append((x['question_id'],x['official_source_url']))
    if len(groups)!=8 or sum(map(len,groups.values()))!=17:
        raise ValueError('快照任务已变化，请复核')
    return groups


def retry(url):
    h = host(url)
    nhsa = h=='www.nhsa.gov.cn'
    attempts = 3 if nhsa else 2 if h=='jtys.sz.gov.cn' else 1
    history = []
    for i in range(attempts):
        legacy = h=='jtys.sz.gov.cn' and i==1
        r = dict(final_url=url, fetch_ok=False, error_note='', attempts=history)
        attempt = dict(timeout=60 if nhsa else 20, legacy=legacy, browser_headers=h in BROWSER)
        history.append(attempt)
        try:
            excerpt = get(url,r,**dict(timeout=attempt['timeout'],browser=h in BROWSER,legacy=legacy))
            final = r['final_url']
            if norm(final)!=norm(url) or urlsplit(final).scheme!='https' or urlsplit(final).path in ('','/','/index.html','/index.htm'):
                raise ValueError('跨域、非 HTTPS 或跳转首页')
            r.update(fetch_ok=True, excerpt_300chars=excerpt)
            break
        except Exception as e:
            attempt['error'] = r['error_note'] = error(e)
            if nhsa and isinstance(e,TimeoutError) and i<2:
                time.sleep(3*(i+1))
                continue
            if h=='jtys.sz.gov.cn' and not legacy and isinstance(e,ssl.SSLError) and 'BAD_ECPOINT' in str(e):
                continue
            break
    r['fetched_at'] = datetime.now(timezone.utc).isoformat()
    return r


def main(offline):
    groups = jobs()
    print('8 URLs / 17 questions; CAAC 404 tracked separately')
    if offline:
        return
    manual = ['# 重试后仍需手工保存（不含另列的民航局 404）','']
    failed = 0
    path = D/'retry_8_results.jsonl'
    tmp = path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8') as out:
        for url,refs in groups.items():
            r = retry(url)
            print(host(url), r['error_note'] or 'OK', flush=True)
            for qid,source in refs:
                print(json.dumps(dict(question_id=qid,official_source_url=source,**r),ensure_ascii=False),file=out)
                if not r['fetch_ok']:
                    failed += 1
                    manual.append(f"- [ ] {qid} <{source}> — {r['error_note']}")
    tmp.replace(path)
    manual.insert(1,f'剩余 {failed} 题；保存后核对发布主体、日期和条款。成功提取不等于答案已核实。')
    (D/'remaining_manual_snapshots.md').write_text('\n'.join(manual)+'\n',encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    main(parser.parse_args().offline)

"""公开引用页只读抓取器：含多层 SSRF 防护（IP/DNS/跳转）、礼貌限速、中文编码识别与 SHA-256 留痕。"""
from __future__ import annotations

import hashlib
import http.client
import ssl
import ipaddress
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Callable, Iterable

from .models import CitationSnapshot

DEFAULT_USER_AGENT = "GEO-Audit-Collector/0.5 (+https://github.com/Drkindhermit0618/GEO_audit_sandbox; academic-research)"
BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal", "metadata"}
MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 上限 2 MB，防止超大响应阻塞
MAX_REDIRECTS = 5

ResolverFn = Callable[[str], Iterable[str]]
TransportFn = Callable[[str, float, str], tuple[int, str, bytes]]

_CHARSET_META_RE = re.compile(
    rb"""<meta[^>]+charset=["']?\s*([a-zA-Z0-9_\-]+)""",
    re.IGNORECASE,
)


class _HTMLTextExtractor(HTMLParser):
    """提取网页 <title> 与去脚本/样式后的纯文本摘要。"""

    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self._skip_depth = 0
        self._title_parts: list[str] = []
        self._body_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = True
        elif t in ("script", "style", "noscript"):
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = False
        elif t in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        cleaned = data.strip()
        if not cleaned:
            return
        if self._in_title:
            self._title_parts.append(cleaned)
        else:
            self._body_parts.append(cleaned)

    @property
    def title(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._title_parts)).strip()

    @property
    def body_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._body_parts)).strip()


def _is_disallowed_ip(ip_str: str) -> bool:
    """判断单个 IPv4/IPv6（含 IPv4 映射 IPv6 如 ::ffff:127.0.0.1）是否属于非公网保留段。"""
    ip = ipaddress.ip_address(ip_str)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        not ip.is_global
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def _default_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return sorted({info[4][0] for info in infos if info and info[4]})


def validate_public_url(
    url: str,
    *,
    resolve_dns: bool = False,
    resolver: ResolverFn | None = None,
) -> str:
    """校验 URL 仅允许公网 http/https，阻断本地回环、私网 IP、IPv4 映射 IPv6 及可选 DNS 内网解析。"""
    if not isinstance(url, str) or re.search(r"[\x00-\x20\x7f\\]", url):
        raise ValueError("网址包含空白或非法字符")
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("请填写完整 http/https 网址")
    if "@" in parsed.netloc or "%" in parsed.netloc or parsed.port == 0:
        raise ValueError("禁止凭据、区域标识或非法端口")
    host = parsed.hostname.rstrip(".").encode("idna").decode().lower()
    if not host or host in BLOCKED_HOSTS or host.endswith((".local", ".internal")):
        raise ValueError("禁止抓取本机或内网保留域名")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
                   for part in host.split(".")) or "." not in host:
            raise ValueError("主机名无效")
        if resolve_dns:
            _public_addresses(host, resolver)
    else:
        if _is_disallowed_ip(host):
            raise ValueError("禁止抓取私网或保留 IP")
    return parsed.geturl()


def _public_addresses(host, resolver):
    ips = list((resolver or _default_resolver)(host))
    if not ips or any(_is_disallowed_ip(ip) for ip in ips):
        raise ValueError("禁止抓取解析到内网/保留 IP 的域名")
    return ips


def decode_html_bytes(raw_bytes: bytes, content_type_charset: str | None = None) -> str:
    """按 HTTP 头 -> meta charset -> UTF-8 -> GB18030 顺序稳健解码中文网页。"""
    candidates: list[str] = []
    if content_type_charset:
        candidates.append(content_type_charset.strip().strip("\"'"))
    m = _CHARSET_META_RE.search(raw_bytes[:4096])
    if m:
        meta_cs = m.group(1).decode("ascii", errors="ignore").strip()
        if meta_cs:
            candidates.append(meta_cs)
    candidates.extend(["utf-8", "gb18030"])

    seen: set[str] = set()
    for enc in candidates:
        key = enc.lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            return raw_bytes.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw_bytes.decode("utf-8", errors="replace")


def extract_html_summary(
    raw_bytes: bytes,
    max_chars: int = 1200,
    *,
    content_type_charset: str | None = None,
) -> tuple[str, str]:
    """从原始字节流提取标题与纯文本摘要（兼容 UTF-8 与 GBK/GB18030 中文站点）。"""
    text = decode_html_bytes(raw_bytes, content_type_charset=content_type_charset)
    parser = _HTMLTextExtractor()
    parser.feed(text)
    parser.close()
    return parser.title[:200], parser.body_text[:max_chars]


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """每跳重定向均强制重跑公网 SSRF 校验并限制最大跳数，阻断 302 跳转内网攻击。"""

    def __init__(
        self,
        *,
        max_redirects: int = MAX_REDIRECTS,
        resolve_dns: bool = True,
        resolver: ResolverFn | None = None,
    ) -> None:
        super().__init__()
        self._max_redirects = max_redirects
        self._resolve_dns = resolve_dns
        self._resolver = resolver
        self._hops = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self._hops += 1
        if self._hops > self._max_redirects:
            raise urllib.error.URLError(f"重定向次数超过上限（{self._max_redirects}）")
        resolved_new = urllib.parse.urljoin(req.full_url, newurl)
        validate_public_url(resolved_new, resolve_dns=self._resolve_dns, resolver=self._resolver)
        return super().redirect_request(req, fp, code, msg, headers, resolved_new)


class _PinnedConnection(http.client.HTTPConnection):
    """连接已核验的地址，不二次解析，不读取代理设置；TLS 校验仍以原主机为准。"""

    def __init__(self, host, port, ip, tls, timeout):
        super().__init__(host, port, timeout=timeout)
        self.ip, self.tls = ip, tls

    def connect(self):
        family = socket.AF_INET6 if ":" in self.ip else socket.AF_INET
        sock = socket.socket(family, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            sock.connect((self.ip, self.port))
            self.sock = (ssl.create_default_context().wrap_socket(sock, server_hostname=self.host)
                         if self.tls else sock)
        except BaseException:
            sock.close()
            raise


def _default_transport(url, timeout, user_agent, *, resolver=None, rate_limit=None):
    for hop in range(MAX_REDIRECTS + 1):
        parts = urllib.parse.urlsplit(validate_public_url(url))
        host = parts.hostname.rstrip(".").encode("idna").decode().lower()
        ip = _public_addresses(host, resolver)[0]
        tls = parts.scheme == "https"
        port = parts.port or (443 if tls else 80)
        conn = _PinnedConnection(host, port, ip, tls, timeout)
        target = urllib.parse.quote(parts.path or "/", safe="/%:@-._~!$&'()*+,;=")
        if parts.query:
            target += "?" + urllib.parse.quote(parts.query, safe="/%?:@-._~!$&'()*+,;=")
        authority = f"[{host}]" if ":" in host else host
        if parts.port:
            authority += f":{port}"
        try:
            if rate_limit:
                rate_limit(url)
            conn.request("GET", target, headers={"Host": authority, "User-Agent": user_agent,
                                                "Accept-Encoding": "identity"})
            with conn.getresponse() as resp:
                if resp.status in {301, 302, 303, 307, 308}:
                    location = resp.getheader("Location")
                    if hop == MAX_REDIRECTS or not location:
                        raise ValueError("重定向过多或缺少地址")
                    url = urllib.parse.urljoin(url, location)
                    continue
                if resp.status != 200:
                    return resp.status, url, b"", None
                if resp.length is not None and resp.length > MAX_RESPONSE_BYTES:
                    raise ValueError("响应超过 2 MiB，未生成哈希")
                length = resp.length
                raw = resp.read(MAX_RESPONSE_BYTES + 1)
                if length is not None and len(raw) != length:
                    raise http.client.IncompleteRead(raw)
                return resp.status, url, raw, resp.headers.get_content_charset()
        finally:
            conn.close()


class PublicPageFetcher:
    """面向公开引用页的合规只读抓取器（支持离线注入 transport 与 resolver 进行单元测试）。"""

    def __init__(
        self,
        *,
        min_interval_sec: float = 1.0,
        timeout_sec: float = 12.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: TransportFn | None = None,
        resolve_dns: bool = False,
        resolver: ResolverFn | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval_sec = max(0.0, float(min_interval_sec))
        self.timeout_sec = float(timeout_sec)
        self.user_agent = user_agent
        self._transport = transport
        self._resolve_dns = resolve_dns
        self._resolver = resolver
        self._clock = clock
        self._sleeper = sleeper
        self._last_host_ts: dict[str, float] = {}

    def _respect_rate_limit(self, url: str) -> None:
        if self.min_interval_sec <= 0:
            return
        host = urllib.parse.urlsplit(url).hostname.rstrip(".").encode("idna").decode().lower()
        now = self._clock()
        prev = self._last_host_ts.get(host)
        if prev is not None:
            wait = self.min_interval_sec - (now - prev)
            if wait > 0:
                self._sleeper(wait)
        self._last_host_ts[host] = self._clock()

    def fetch_citation(
        self,
        *,
        platform: str,
        question_id: str,
        round_no: int,
        citation_index: int,
        url: str,
    ) -> CitationSnapshot:
        """抓取单条公开引用页并计算原始响应体 SHA-256 哈希。"""
        fields = dict(platform=platform, question_id=question_id, round_no=round_no,
                      citation_index=citation_index, url=url)
        try:
            safe = validate_public_url(url)
            if self._transport is None:
                status, final_url, raw, charset = _default_transport(
                    safe, self.timeout_sec, self.user_agent, resolver=self._resolver,
                    rate_limit=self._respect_rate_limit)
            else:
                validate_public_url(safe, resolve_dns=self._resolve_dns, resolver=self._resolver)
                self._respect_rate_limit(safe)
                status, final_url, raw = self._transport(safe, self.timeout_sec, self.user_agent)
                validate_public_url(final_url, resolve_dns=self._resolve_dns, resolver=self._resolver)
                charset = None
            fields.update(http_status=status, final_url=final_url)
            if status != 200:
                return CitationSnapshot(**fields, error=f"HTTP {status}",
                                        retryable=status in (408, 429) or 500 <= status <= 599)
            if not raw or len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError("响应为空或超过 2 MiB，未生成哈希")
            title, excerpt = extract_html_summary(raw, content_type_charset=charset)
            return CitationSnapshot(**fields, title=title, text_excerpt=excerpt,
                                    snapshot_sha256=hashlib.sha256(raw).hexdigest())
        except (ValueError, OSError, RuntimeError, http.client.HTTPException, AssertionError) as exc:
            temporary = isinstance(exc, (OSError, http.client.HTTPException)) and not isinstance(exc, ssl.SSLError)
            detail = str(exc) if type(exc) is ValueError else "读取失败"
            return CitationSnapshot(**fields, error=f"{type(exc).__name__}: {detail}",
                                    retryable=temporary)

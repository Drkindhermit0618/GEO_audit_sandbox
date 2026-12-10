"""公开引用页只读抓取器：含 SSRF 防护、礼貌限速、纯标准库 HTML 提取与 SHA-256 留痕。"""
from __future__ import annotations

import hashlib
import ipaddress
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Callable

from .models import CitationSnapshot, utc_now_iso

DEFAULT_USER_AGENT = "GEO-Audit-Collector/0.1 (+https://github.com/HelloHermit/GEO_bowen; academic-research)"
BLOCKED_HOSTS = {"localhost", "localhost.localdomain", "metadata.google.internal"}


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


def validate_public_url(url: str) -> str:
    """校验 URL 仅允许公网 http/https，阻断本地回环与内网保留地址（SSRF 防护）。"""
    parsed = urllib.parse.urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"仅允许 http/https 协议：{url}")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError(f"缺少主机名：{url}")
    if host in BLOCKED_HOSTS or host.endswith(".local") or host.endswith(".internal"):
        raise ValueError(f"禁止抓取本机或内网保留域名：{host}")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError(f"禁止抓取私网或保留 IP：{host}")
    except ValueError as exc:
        if "禁止抓取" in str(exc):
            raise
        # 非 IP 形式则视为正常公网域名
    return parsed.geturl()


def extract_html_summary(raw_bytes: bytes, max_chars: int = 1200) -> tuple[str, str]:
    """从原始字节流提取标题与纯文本摘要。"""
    text = raw_bytes.decode("utf-8", errors="replace")
    parser = _HTMLTextExtractor()
    parser.feed(text)
    parser.close()
    return parser.title[:200], parser.body_text[:max_chars]


TransportFn = Callable[[str, float, str], tuple[int, str, bytes]]


def _default_transport(url: str, timeout: float, user_agent: str) -> tuple[int, str, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        status = getattr(resp, "status", 200)
        final_url = resp.geturl()
        body = resp.read(2 * 1024 * 1024)  # 上限 2 MB，防止超大响应阻塞
        return int(status), final_url, body


class PublicPageFetcher:
    """面向公开引用页的合规只读抓取器（支持离线注入 transport 进行单元测试）。"""

    def __init__(
        self,
        *,
        min_interval_sec: float = 1.0,
        timeout_sec: float = 12.0,
        user_agent: str = DEFAULT_USER_AGENT,
        transport: TransportFn | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval_sec = max(0.0, float(min_interval_sec))
        self.timeout_sec = float(timeout_sec)
        self.user_agent = user_agent
        self._transport = transport or _default_transport
        self._clock = clock
        self._sleeper = sleeper
        self._last_host_ts: dict[str, float] = {}

    def _respect_rate_limit(self, url: str) -> None:
        if self.min_interval_sec <= 0:
            return
        host = (urllib.parse.urlparse(url).hostname or "").lower()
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
        try:
            safe_url = validate_public_url(url)
        except ValueError as exc:
            return CitationSnapshot(
                platform=platform,
                question_id=question_id,
                round_no=round_no,
                citation_index=citation_index,
                url=url,
                error=str(exc),
                fetched_at=utc_now_iso(),
            )

        self._respect_rate_limit(safe_url)
        try:
            status, final_url, raw = self._transport(safe_url, self.timeout_sec, self.user_agent)
            title, excerpt = extract_html_summary(raw)
            sha = hashlib.sha256(raw).hexdigest()
            return CitationSnapshot(
                platform=platform,
                question_id=question_id,
                round_no=round_no,
                citation_index=citation_index,
                url=safe_url,
                final_url=final_url,
                http_status=status,
                title=title,
                text_excerpt=excerpt,
                snapshot_sha256=sha,
                fetched_at=utc_now_iso(),
            )
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
            return CitationSnapshot(
                platform=platform,
                question_id=question_id,
                round_no=round_no,
                citation_index=citation_index,
                url=safe_url,
                error=f"{type(exc).__name__}: {exc}",
                fetched_at=utc_now_iso(),
            )

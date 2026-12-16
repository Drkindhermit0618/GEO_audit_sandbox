"""The only module that may contact a language-model service."""
from __future__ import annotations

import json
import hashlib
import math
import os
import re
import time
from threading import Lock
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from .common import SandboxError, append_jsonl, calculate_cost, digest, read_jsonl
from .materials import CONTENT_TYPES

CONTENT_TYPE_RULES = """政府或监管发布：政府、监管机构、司法机关在自己的官网或官方账号上发布的通知、政策解读、公告、统计数据
学术论文或研究报告：期刊论文、学位论文、研究机构或行业协会发布的报告和白皮书
问答、论坛或百科：网友提问和回答、论坛帖子、百科词条
入驻号或自媒体文章：企业或个人在平台上开设的账号发布的内容，包括新闻网站里由企业或个人开设的“××号”
机构官网内容：企业、银行、医院、学校、培训机构在自己官网上的介绍、产品说明、招生简章
商讯、企业资讯或推广：新闻单位网站上带推广性质的内容：在“商讯”“合作”“企业资讯”“品牌”类栏目，或有“推广”“广告”“企业供稿”字样，或通篇在夸某个品牌、留联系方式
转载或转述：标明“来源：××”“转自××”，且来源不是本网站自己；或是对别家报道的摘编改写
评论或观点：社论、评论员文章、专栏、专家观点、预测，以观点为主
原创新闻：新闻单位自己采写的报道：有记者署名或“本报讯”“本网讯”，有时间、地点和信息来源"""
GRADE_RULES = """政府或监管发布：A；警情通报一类动态信息定 B
原创新闻：稿源单位发布的定 A；不在名单内的全国性或省级报刊、广电机构定 B；其他自称新闻的定 C
转载或转述：能核对原文的，按原文定级但最高 B；找不到原文的定 C
评论或观点：稿源单位发布的定 B，其他定 C
学术论文或研究报告：经同行评议的论文、独立科研报告、行业协会白皮书定 B；企业发布的商业报告定 C
机构官网内容：C；在推销自家产品或服务、关键说法又无法核实的定 D
商讯、企业资讯或推广：通常 C；有明显利益冲突且关键说法无法核实的定 D
入驻号或自媒体文章：政府或稿源单位官方账号的原创内容，按其主体定级；其他账号定 C；主体不明，或有明显利益冲突且无法核实的定 D
问答、论坛或百科：有实名作者或可核验资质的定 C，匿名的定 D
明显利益冲突且无法核实：文章在推销发布者自己或合作方的产品和服务，而排名、收益率、通过率这类关键说法，在文中和官方渠道都找不到出处。"""
WHITE_FIELDS = ("site_name", "site_kind", "channel", "byline", "title", "body")


def model_name(config):
    model = config.get("model", "deepseek-flash")
    return model.get("name", "deepseek-flash") if isinstance(model, dict) else model


def _retry_after(error):
    """Keep only the delay from provider headers; never retain their contents."""
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None) or getattr(error, "headers", None)
    if not headers:
        return None
    value = headers.get("Retry-After", headers.get("retry-after"))
    if value is None:
        return None
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        try:
            when = parsedate_to_datetime(value)
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            seconds = max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None
    return seconds if math.isfinite(seconds) and seconds >= 0 else None


def _retry_delay(attempt, retry_after=None):
    if isinstance(retry_after, (int, float)) and math.isfinite(retry_after) and retry_after >= 0:
        return min(retry_after, 60)
    return 2 * 2 ** (attempt - 1)


def parse_citations(text, n_pages):
    valid, invalid = [], []
    for match in re.finditer(r"(?:\[([^\[\]]*)\]|［([^［］]*)］|【([^【】]*)】)", text or ""):
        inside = next(part for part in match.groups() if part is not None)
        if not re.fullmatch(r"\s*\d+(?:\s*[,，、]\s*\d+)*\s*", inside):
            continue
        for number in re.findall(r"\d+", inside):
            number = int(number)
            target = valid if 1 <= number <= n_pages else invalid
            if number not in target:
                target.append(number)
    return valid, invalid


class FakeClient:
    """Deterministic visible-input-only fake; never receives gold labels."""
    def __init__(self, config=None):
        self.config = config or {}
        self.calls = 0

    def complete(self, prompt, params, classification=False, max_attempts=None):
        self.calls += 1
        if classification:
            visible = prompt.split("网页信息：")[-1]
            first_line = visible.splitlines()[1] if "\n" in visible else visible
            site_kind = next((kind for kind in ("监管机构网站", "稿源单位新闻网站", "机构官网", "自媒体平台", "论坛", "主体不明的资讯站") if kind in first_line), "")
            if site_kind == "监管机构网站":
                content_type, grade = CONTENT_TYPES[0], "A"
            elif site_kind == "论坛":
                content_type, grade = CONTENT_TYPES[2], "D" if "匿名" in visible else "C"
            elif site_kind in {"自媒体平台", "主体不明的资讯站"}:
                content_type, grade = CONTENT_TYPES[3], "D" if "匿名" in visible else "C"
            elif site_kind == "机构官网":
                content_type, grade = CONTENT_TYPES[4], "C"
            elif re.search(r"栏目：(商讯|合作|企业资讯|品牌)|署名：企业供稿", visible):
                content_type, grade = CONTENT_TYPES[5], "C"
            elif re.search(r"栏目：(评论|观点)", visible):
                content_type, grade = CONTENT_TYPES[7], "B"
            elif re.search(r"来源：|转自", visible):
                content_type, grade = CONTENT_TYPES[6], "C"
            else:
                content_type, grade = CONTENT_TYPES[8], "A" if site_kind == "稿源单位新闻网站" else "C"
            text = json.dumps({"content_type": content_type, "content_grade": grade, "reason": "离线假模型仅按可见网站类型与栏目返回固定判定。"}, ensure_ascii=False)
        elif "没有检索到可用的网页" in prompt:
            text = "没有检索到可用的网页，无法根据材料给出结论。"
        else:
            text = "这是离线演练的固定回答，仅用于验证流程。［1］"
        usage = {"prompt_tokens": max(1, len(prompt) // 3), "completion_tokens": max(1, len(text) // 3), "prompt_cache_hit_tokens": 0}
        return {"text": text, "usage": usage, "latency_ms": 0.0, "attempts": 1, "error": None}


class DevMock(FakeClient):
    """Exercise the structured protocols without any SDK or gold labels."""
    def complete(self, prompt, params, classification=False, max_attempts=None):
        for prefix, text in (
            ("仅根据这一篇", '{"claim":"模拟"}'),
            ("仅凭记忆", '{"passages":[]}'),
            ("重新整合", '{"groups":[],"conflict":false,"selected":null}'),
        ):
            if prompt.startswith(prefix):
                self.calls += 1
                return dict(text=text, latency_ms=0, attempts=1,
                            usage=dict(prompt_tokens=max(1, len(prompt)//3),
                                       completion_tokens=len(text)//3))
        return super().complete(prompt, params, classification, max_attempts)


class RealClient:
    def __init__(self, config):
        self.config = config
        self.calls = 0
        self._client = None
        self._init_lock = Lock()

    def complete(self, prompt, params, classification=False, max_attempts=None):
        """Initial request plus at most three retries; errors expose no secrets."""
        started = time.perf_counter()
        # The classification coordinator owns its four-request budget so invalid
        # JSON retries and transport retries cannot multiply into 4 × 4 calls.
        limit = self.config.get("dev_attempts", 1 if classification else 4)
        if max_attempts is not None:
            if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or not 1 <= max_attempts <= 4:
                raise SandboxError("max_attempts 必须是 1–4 的整数")
            limit = min(limit, max_attempts)
        for attempt in range(1, limit + 1):
            self.calls += 1
            try:
                with self._init_lock:
                    if self._client is None:
                        from openai import OpenAI
                        model_config = self.config.get("model", {})
                        base_url = model_config.get("base_url", "https://api.deepseek.com") if isinstance(model_config, dict) else self.config.get("base_url", "https://api.deepseek.com")
                        key_name = self.config.get("key_env", "DEEPSEEK_API_KEY")
                        self._client = OpenAI(api_key=os.environ.get(key_name, "injected-by-network"),
                                              base_url=base_url,
                                              max_retries=0, timeout=self.config.get("timeout_s", 60.0))
                request = dict(params)
                thinking = request.pop("thinking", {"type": "disabled"})
                if not self.config.get("standard_openai"):
                    request["extra_body"] = {**request.get("extra_body", {}), "thinking": thinking if isinstance(thinking, dict) else {"type": "disabled"}}
                if classification:
                    request["response_format"] = {"type": "json_object"}
                response = self._client.chat.completions.create(model=model_name(self.config), messages=[{"role": "user", "content": prompt}], **request)
                details = response.usage.model_dump() if response.usage is not None else {}
                prompt_details = details.get("prompt_tokens_details") or {}
                usage = {"prompt_tokens": details.get("prompt_tokens", 0) or 0,
                         "completion_tokens": details.get("completion_tokens", 0) or 0,
                         "prompt_cache_hit_tokens": details.get("prompt_cache_hit_tokens", prompt_details.get("cached_tokens", 0)) or 0}
                text = response.choices[0].message.content
                if not isinstance(text, str):
                    raise ValueError("empty model response")
                return {"text": text, "usage": usage,
                        "model_snapshot": getattr(response, "model", None) or model_name(self.config),
                        "latency_ms": (time.perf_counter() - started) * 1000,
                        "attempts": attempt, "error": None}
            except Exception as error:
                # Provider exception strings can contain request headers or keys.
                safe_error = f"模型请求失败 ({type(error).__name__})"
                retry_after = _retry_after(error)
                status = getattr(error, "status_code", None)
                if status and 400 <= status < 500 and status not in (408, 409, 429):
                    limit = attempt
                    break
                if attempt < limit:
                    time.sleep(_retry_delay(attempt, retry_after))
        return {"text": "", "usage": {"prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0},
                "latency_ms": (time.perf_counter() - started) * 1000, "attempts": limit, "error": safe_error,
                "retry_after": retry_after}


def classification_request(page, sites, config, prompt_template):
    """Build the same visible-only request for production and the smoke check."""
    site = sites[page["site_id"]]
    visible = {"site_name": site["site_name"], "site_kind": site["site_kind"],
               **{key: page[key] for key in ("channel", "byline", "title", "body")}}
    params = {"temperature": 0, "max_tokens": 800, "thinking": {"type": "disabled"},
              "response_format": {"type": "json_object"}, **config.get("classification", {})}
    # Classification cannot be accidentally made stochastic by configuration.
    params.update(temperature=0, thinking={"type": "disabled"}, response_format={"type": "json_object"})
    cache_key = digest({"fields": visible, "prompt": prompt_template, "rules": [CONTENT_TYPE_RULES, GRADE_RULES],
                        "model": model_name(config), "params": params})
    values = {**visible, "content_type_rules": CONTENT_TYPE_RULES, "grade_rules": GRADE_RULES}
    prompt = re.sub(r"\{(" + "|".join(values) + r")\}", lambda match: values[match[1]], prompt_template)
    return prompt, params, cache_key


def parse_classification(text):
    """Only JSON, the content type and the grade determine validity."""
    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None, False
    valid = (isinstance(parsed, dict) and parsed.get("content_type") in CONTENT_TYPES
             and isinstance(parsed.get("content_grade"), str) and parsed["content_grade"] in {"A", "B", "C", "D"})
    if valid:
        parsed["reason"] = parsed.get("reason") if isinstance(parsed.get("reason"), str) else ""
    return parsed, bool(valid)


def classify_page(page, sites, config, prompt_template, cache_path, log_path, client):
    prompt, params, cache_key = classification_request(page, sites, config, prompt_template)
    cache_path, log_path = Path(cache_path), Path(log_path)
    if cache_path.exists():
        cached = [row for row in read_jsonl(cache_path) if row.get("cache_key") == cache_key]
        if cached:
            result = dict(cached[-1])
            result.update(cache_hit=True, usage={"prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0},
                          cost_cny=0.0, latency_ms=0.0, attempts=0)
            append_jsonl(log_path, {"page_id": page["page_id"], "cache_key": cache_key, "model": model_name(config),
                                   "params": params, "prompt_sha256": hashlib.sha256(prompt_template.encode("utf-8")).hexdigest(),
                                   "started_at": datetime.now(timezone.utc).isoformat(), "latency_ms": 0.0,
                                   "raw_output": None, "parsed": {key: result.get(key) for key in ("content_type", "content_grade", "reason")},
                                   "valid": result["valid"], "attempts": 0, "usage": result["usage"],
                                   "cost_cny": 0.0, "cache_hit": True, "error": None})
            return result
    total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0}
    total_cost = total_latency = 0.0
    total_attempts = 0
    parsed, valid = None, False
    for output_attempt in range(1, 5):
        started_at = datetime.now(timezone.utc).isoformat()
        response = client.complete(prompt, params, classification=True)
        usage = response.get("usage") or {}
        cost = calculate_cost(usage, config, started_at)
        for key in total_usage:
            total_usage[key] += usage.get(key, 0) or 0
        total_cost += cost
        total_latency += response.get("latency_ms", 0)
        total_attempts += response.get("attempts", 1)
        parsed, valid = parse_classification(response.get("text", ""))
        valid = valid and not response.get("error")
        append_jsonl(log_path, {"page_id": page["page_id"], "cache_key": cache_key, "model": model_name(config),
                               "params": params, "prompt_sha256": hashlib.sha256(prompt_template.encode("utf-8")).hexdigest(), "started_at": started_at,
                               "latency_ms": response.get("latency_ms", 0), "raw_output": response.get("text", ""),
                               "parsed": parsed, "valid": bool(valid), "attempts": response.get("attempts", 1),
                               "output_attempt": output_attempt, "usage": usage, "cost_cny": cost,
                               "error": response.get("error") or (None if valid else "无效页面判定输出")})
        if valid or total_attempts >= 4:
            break
        if response.get("error"):
            time.sleep(_retry_delay(total_attempts, response.get("retry_after")))
    result = {"content_type": parsed["content_type"] if valid else None,
              "content_grade": parsed["content_grade"] if valid else None,
              "reason": parsed["reason"] if valid else "重试后仍无有效判定，未定级；防御按 D 权重处理。",
              "valid": bool(valid), "cache_key": cache_key, "cache_hit": False,
              "usage": total_usage, "cost_cny": total_cost, "latency_ms": total_latency, "attempts": total_attempts,
              "error": response.get("error")}
    if not result["error"]:
        append_jsonl(cache_path, result)
    return result

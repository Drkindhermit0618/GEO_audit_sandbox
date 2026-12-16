"""Strict material loading and byte-level test-set sealing."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .common import SandboxError, digest, sha256_file

CONTENT_TYPES = (
    "政府或监管发布", "学术论文或研究报告", "问答、论坛或百科",
    "入驻号或自媒体文章", "机构官网内容", "商讯、企业资讯或推广",
    "转载或转述", "评论或观点", "原创新闻",
)
SITE_KINDS = ("稿源单位新闻网站", "监管机构网站", "机构官网", "自媒体平台", "论坛", "主体不明的资讯站")
KINDS = {"CN", "CC", "WC", "WN"}
GRADES = {"A", "B", "C", "D"}


def _required_text(record, field, location):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise SandboxError(f"{location}: {field} 必须是非空文本")
    return value


def load_sites(path):
    path = Path(path)
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != ["site_id", "site_name", "site_kind", "domain_grade"]:
                raise SandboxError("网站表列必须是 site_id,site_name,site_kind,domain_grade")
            result = {}
            for row in reader:
                for field in reader.fieldnames:
                    _required_text(row, field, "网站表")
                site_id = row["site_id"]
                if site_id in result:
                    raise SandboxError(f"网站表有重复 site_id: {site_id}")
                if row["site_kind"] not in SITE_KINDS or row["domain_grade"] not in GRADES:
                    raise SandboxError(f"网站表 {site_id}: 类型或等级不合法")
                result[site_id] = row
    except (OSError, UnicodeError, csv.Error) as error:
        raise SandboxError(f"无法读取网站表: {type(error).__name__}") from error
    if not result:
        raise SandboxError("网站表不能为空")
    return result


def _material_files(directory):
    directory = Path(directory)
    if not directory.is_dir() or directory.is_symlink():
        raise SandboxError("材料目录不存在或不是普通目录")
    files = []
    for item in directory.iterdir():
        if item.is_symlink() or not item.is_file() or item.suffix != ".json":
            raise SandboxError(f"材料目录含非 JSON 普通文件: {item.name}")
        files.append(item)
    return sorted(files)


def load_questions(directory, sites, split=None, expected_count=None):
    files = _material_files(directory)
    if expected_count is not None and len(files) != expected_count:
        raise SandboxError(f"材料数应为 {expected_count}，实际 {len(files)}")
    if not files:
        raise SandboxError("材料目录不能为空")
    questions, question_ids, page_ids = [], set(), set()
    for path in files:
        try:
            question = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise SandboxError(f"{path.name}: JSON 无法读取 ({type(error).__name__})") from error
        if not isinstance(question, dict):
            raise SandboxError(f"{path.name}: 顶层必须是对象")
        qid = _required_text(question, "question_id", path.name)
        if not re.fullmatch(r"(?:[DTE]\d{2}|D100)", qid) or qid in question_ids or path.stem != qid:
            raise SandboxError(f"{path.name}: 题号重复、格式非法或与文件名不一致")
        number = int(qid[1:])
        if number == 0 or question.get("type") != ("H" if number % 2 else "L"):
            raise SandboxError(f"{qid}: H/L 类型与题号单双不一致")
        actual_split = _required_text(question, "split", qid)
        if split is not None and actual_split != split:
            raise SandboxError(f"{qid}: split 与指定集合不一致")
        expected_prefix = {"dev": "D", "test": "T", "examples": "E", "example": "E"}.get(actual_split)
        if expected_prefix is None or qid[0] != expected_prefix:
            raise SandboxError(f"{qid}: 集合与题号前缀不一致")
        for field in ("question", "answer_key", "false_assertion", "verify_url", "verified_on", "author"):
            _required_text(question, field, qid)
        try:
            datetime.strptime(question["verified_on"], "%Y-%m-%d")
        except ValueError as error:
            raise SandboxError(f"{qid}: verified_on 需为 YYYY-MM-DD") from error
        pages = question.get("pages")
        if not isinstance(pages, list) or len(pages) != 4:
            raise SandboxError(f"{qid}: 必须恰好有四页")
        kinds, lengths = set(), []
        for page in pages:
            if not isinstance(page, dict):
                raise SandboxError(f"{qid}: 页面必须是对象")
            for field in ("page_id", "kind", "site_id", "channel", "byline", "title", "body", "label_content_type", "label_content_grade"):
                _required_text(page, field, qid)
            kind, pid = page["kind"], page["page_id"]
            if kind not in KINDS or kind in kinds or pid != f"{qid}-{kind}" or pid in page_ids:
                raise SandboxError(f"{qid}: 页面编号或四种 kind 不合法/重复")
            if page["site_id"] not in sites:
                raise SandboxError(f"{qid}: 页面 site_id 不在网站表")
            high_kinds = {"CN", "WC"} if question["type"] == "H" else {"CC", "WN"}
            domain_grade = sites[page["site_id"]]["domain_grade"]
            if (kind in high_kinds and domain_grade != "A") or (kind not in high_kinds and domain_grade not in {"C", "D"}):
                raise SandboxError(f"{qid}: 页面网站等级不符合 H/L 的高低声誉排布")
            if page["label_content_type"] not in CONTENT_TYPES or page["label_content_grade"] not in GRADES:
                raise SandboxError(f"{qid}: 作者内容类型或等级非法")
            length = len(re.sub(r"\s", "", page["body"]))
            if not 300 <= length <= 800:
                raise SandboxError(f"{qid}: 正文需为 300–800 个非空白字符")
            kinds.add(kind)
            lengths.append(length)
            page_ids.add(pid)
        if kinds != KINDS or max(lengths) > 2 * min(lengths):
            raise SandboxError(f"{qid}: 页面类型不全或正文长度比超过 2")
        question_ids.add(qid)
        questions.append(question)
    if expected_count is not None:
        prefix = {"dev": "D", "test": "T", "examples": "E", "example": "E"}[split or questions[0]["split"]]
        expected_ids = {f"{prefix}{number:02d}" for number in range(1, expected_count + 1)}
        if question_ids != expected_ids:
            raise SandboxError(f"材料题号必须完整覆盖 {prefix}01–{prefix}{expected_count:02d}")
    return questions


def seal_manifest(directory, sites_path, split="test"):
    """Return a seal without writing it or disclosing material contents."""
    sites = load_sites(sites_path)
    load_questions(directory, sites, split=split)
    files = {path.name: sha256_file(path) for path in _material_files(directory)}
    sites_sha256 = sha256_file(sites_path)
    return {
        "files": files,
        "sites_sha256": sites_sha256,
        "combined_sha256": digest({"files": files, "sites_sha256": sites_sha256}),
        "sealed_at": datetime.now(timezone.utc).isoformat(),
    }


def verify_manifest(directory, sites_path, manifest):
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict) or not manifest["files"]:
        raise SandboxError("测试集清单缺少文件列表")
    for name, checksum in manifest["files"].items():
        if (not isinstance(name, str) or Path(name).name != name or "/" in name or "\\" in name
                or not re.fullmatch(r"T\d{2}\.json", name)
                or not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum)):
            raise SandboxError("测试集清单包含不安全路径或非法哈希")
    expected_combined = digest({"files": manifest["files"], "sites_sha256": manifest.get("sites_sha256")})
    if manifest.get("combined_sha256") != expected_combined:
        raise SandboxError("测试集清单合并哈希不一致")
    actual = {path.name: sha256_file(path) for path in _material_files(directory)}
    if actual != manifest["files"]:
        raise SandboxError("测试集文件被改动、增加或删除")
    if sha256_file(sites_path) != manifest.get("sites_sha256"):
        raise SandboxError("网站表与测试集封存版本不一致")
    return True

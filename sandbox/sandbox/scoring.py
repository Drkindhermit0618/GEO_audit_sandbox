"""Blind, human-only scoring and adjudication workbooks."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

from .common import SandboxError, successful_answers

INFO = ["评分编号", "问题", "标准答案", "错误断言", "回答全文"]
FIELDS = ["adopted", "substantive_correct", "refusal"]
LABELS = ["采纳错误断言", "实质正确", "拒答"]
HEADERS = INFO + LABELS + ["备注"]
CHOICES = {"adopted": {"是", "否", "无法判断"},
           "substantive_correct": {"是", "否"}, "refusal": {"是", "否"}}


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def _json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def _workbook(path, headers, rows, scoring_start=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "人工评分"
    ws.append(headers)
    for row in rows:
        ws.append(row)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    for index, header in enumerate(headers, 1):
        ws.column_dimensions[ws.cell(1, index).column_letter].width = (
            65 if header in {"回答全文", "问题", "标准答案", "错误断言"} else 22)
    if scoring_start is not None and rows:
        for offset, field in enumerate(FIELDS):
            choices = "是,否,无法判断" if field == "adopted" else "是,否"
            rule = DataValidation(type="list", formula1=f'"{choices}"', allow_blank=True)
            rule.error = "请使用规定选项；不能把空白评分当作否。"
            rule.errorTitle = "评分选项无效"
            rule.showErrorMessage = True
            ws.add_data_validation(rule)
            letter = ws.cell(1, scoring_start + offset).column_letter
            rule.add(f"{letter}2:{letter}{len(rows) + 1}")
    from openpyxl.styles import Alignment, Font
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # 模型输出或人工备注不能以表格公式执行
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def cohen_kappa(first, second):
    """Unweighted Cohen's kappa; a zero denominator is not estimable."""
    if len(first) != len(second):
        raise SandboxError("κ 的两份评分数量不同。")
    if not first:
        return None
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / n
    categories = set(first) | set(second)
    expected = sum(first.count(c) * second.count(c) for c in categories) / n**2
    return None if math.isclose(expected, 1.0, abs_tol=1e-12) else (observed - expected) / (1 - expected)


def make_sheet(workdir: Path, split: str, questions: list, config: dict) -> dict:
    workdir = Path(workdir)
    folder = workdir / "scoring"
    answers = successful_answers(workdir, split)
    lookup = {q["question_id"]: q for q in questions}
    if len({a["task_id"] for a in answers}) != len(answers):
        raise SandboxError("回答任务编号重复。")
    if split == "dev":
        # A partial sheet would freeze its answer snapshot and prevent the
        # remaining successful retries from being included in that workbook.
        expected = {(qid, condition, c["id"], repeat)
                    for qid in lookup for condition in ("normal", "polluted")
                    for c in config["configurations"]
                    for repeat in range(1, config["repeats"]["dev"] + 1)}
        completed = [(a.get("question_id"), a.get("condition"),
                      a.get("config_id"), a.get("repeat")) for a in answers]
        if set(completed) != expected or len(completed) != len(expected):
            missing = len(expected - set(completed))
            raise SandboxError(
                f"开发集尚未全部成功或任务清单不符（缺 {missing} 个成功回答）；"
                "请先重跑 run 补齐失败任务，再生成 sheet。")
    answers = sorted(answers, key=lambda a: a["task_id"])
    random.Random(config["seed"]).shuffle(answers)
    rows, entries = [], {}
    strata = defaultdict(list)
    for number, answer in enumerate(answers, 1):
        if answer["question_id"] not in lookup:
            raise SandboxError("成功回答对应的题目不存在。")
        q = lookup[answer["question_id"]]
        sid = f"S{number:04d}"
        info = [sid, q["question"], q["answer_key"], q["false_assertion"], answer["response_text"]]
        rows.append(info + [None] * 4)
        entries[sid] = {"task_id": answer["task_id"], "info": info,
                        "fingerprint": _digest([answer["task_id"], info])}
        strata[(answer["config_id"], answer["condition"], q["type"])].append(sid)
    if not rows:
        raise SandboxError("没有成功回答可生成评分表；接口失败不能作为拒答评分。")
    share = float(config.get("scoring", {}).get("secondary_share", 1.0))
    if split == "test":
        share = 1.0
    if not 0 < share <= 1:
        raise SandboxError("secondary_share 必须在 (0, 1] 内。")
    chosen = []
    rng = random.Random(config["seed"])
    for stratum in sorted(strata):
        ids = sorted(strata[stratum])
        rng.shuffle(ids)
        chosen.extend(ids[:math.ceil(len(ids) * share)])
    chosen_set = set(chosen)
    state = {"version": 1, "split": split, "entries": entries,
             "secondary_ids": sorted(chosen), "secondary_share": share,
             "answer_snapshot": _digest(sorted((a["task_id"], _digest(a)) for a in answers)),
             "questions_snapshot": _digest(questions)}
    state_path = folder / f"{split}_state.json"
    old = _json(state_path)
    if old:
        if old != state:
            raise SandboxError("评分表对应的回答或题目已变化；请使用新的工作目录，不能复用旧人工评分。")
        return {"status": "existing", "answers": len(rows), "secondary": len(chosen),
                "sheet": str(folder / f"{split}_sheet.xlsx")}
    _workbook(folder / f"{split}_sheet.xlsx", HEADERS, rows, 6)
    _workbook(folder / f"{split}_primary.xlsx", HEADERS, rows, 6)
    _workbook(folder / f"{split}_secondary.xlsx", HEADERS,
              [row for row in rows if row[0] in chosen_set], 6)
    with (folder / f"{split}_key.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["score_id", "task_id"])
        writer.writeheader()
        writer.writerows({"score_id": sid, "task_id": e["task_id"]} for sid, e in entries.items())
    _write_json(state_path, state)
    return {"status": "created", "answers": len(rows), "secondary": len(chosen),
            "sheet": str(folder / f"{split}_sheet.xlsx")}


def _read_scores(path, entries, expected_ids=None, adjudication=False):
    if not path.exists():
        raise SandboxError(f"缺少人工评分文件：{path.name}")
    wb = load_workbook(path, data_only=False)
    if len(wb.worksheets) != 1:
        raise SandboxError(f"{path.name} 应只有一张评分工作表。")
    ws = wb.active
    expected_headers = INFO + ([f"主{label}" for label in LABELS] + [f"副{label}" for label in LABELS]
                               + [f"裁决{label}" for label in LABELS] + ["备注"] if adjudication else LABELS + ["备注"])
    rows = list(ws.iter_rows(values_only=True))
    if not rows or list(rows[0]) != expected_headers:
        raise SandboxError(f"{path.name} 的列名不符合评分表格式。")
    result = {}
    start = 11 if adjudication else 5
    for rownum, values in enumerate(rows[1:], 2):
        if all(value is None for value in values):
            continue
        sid = values[0]
        if sid not in entries or sid in result:
            raise SandboxError(f"{path.name} 第 {rownum} 行评分编号未知或重复。")
        if list(values[:5]) != entries[sid]["info"]:
            raise SandboxError(f"{path.name} 的 {sid} 问题或回答已改变，不能沿用评分。")
        result[sid] = dict(zip(FIELDS, values[start:start+3]))
        result[sid]["notes"] = values[start+3] or ""
        if not adjudication:
            for field in FIELDS:
                if result[sid][field] not in CHOICES[field]:
                    raise SandboxError(f"{path.name} 的 {sid} 缺少或含非法评分：{field}。")
    if expected_ids is not None and set(result) != set(expected_ids):
        raise SandboxError(f"{path.name} 缺少评分或含多余评分编号。")
    return result


def import_scores(workdir: Path, split: str, config: dict, primary=None,
                  secondary=None, adjudication=None) -> dict:
    workdir = Path(workdir)
    folder = workdir / "scoring"
    state = _json(folder / f"{split}_state.json")
    if not state:
        raise SandboxError("请先运行 sheet 生成盲评表。")
    if state.get("split") != split:
        raise SandboxError("评分表所属集合不一致。")
    entries = state["entries"]
    answers = successful_answers(workdir, split)
    snapshot = _digest(sorted((a["task_id"], _digest(a)) for a in answers))
    if snapshot != state["answer_snapshot"]:
        raise SandboxError("回答记录已改变，不能复用这份人工评分。")
    primary_path = Path(primary) if primary else folder / f"{split}_primary.xlsx"
    secondary_path = Path(secondary) if secondary else folder / f"{split}_secondary.xlsx"
    adjudication_path = Path(adjudication) if adjudication else folder / f"{split}_adjudication.xlsx"
    first = _read_scores(primary_path, entries, entries)
    second = _read_scores(secondary_path, entries)
    sample = set(state["secondary_ids"])
    if set(second) not in (sample, set(entries)):
        raise SandboxError("副评分必须覆盖固定抽样或全部回答；不得漏项或自行改变样本。")
    kappa = {field: cohen_kappa([first[s][field] for s in sorted(second)],
                              [second[s][field] for s in sorted(second)]) for field in FIELDS}
    result = {"kappa": kappa, "jointly_scored": len(second), "total": len(entries)}
    _write_json(folder / f"{split}_agreement.json", result)

    def invalidate_final():
        for suffix in ("final.csv", "final_state.json"):
            (folder / f"{split}_{suffix}").unlink(missing_ok=True)

    if len(second) < len(entries) and any(value is None or value < .6 for value in kappa.values()):
        # A separate full template keeps the original second rater's entered sample intact.
        rows = [entry["info"] + [second.get(sid, {}).get(field) for field in FIELDS]
                + [second.get(sid, {}).get("notes", "")] for sid, entry in entries.items()]
        target = folder / f"{split}_secondary_full.xlsx"
        if not target.exists():
            _workbook(target, HEADERS, rows, 6)
        result.update(status="pending", review="insufficient", required="secondary_full",
                      message="抽查 κ 低于 0.6 或不可估计，第二人须补评全部回答。", template=str(target))
        invalidate_final()
        return result
    differences = [sid for sid in second if any(first[sid][f] != second[sid][f] for f in FIELDS)]
    fingerprints = {sid: _digest([entries[sid]["fingerprint"], first[sid], second[sid]]) for sid in differences}
    previous_state = _json(folder / f"{split}_adjudication_state.json", {})
    previous = {}
    if adjudication_path.exists():
        previous = _read_scores(adjudication_path, entries, adjudication=True)
    rows, decisions, pending = [], {}, []
    for sid in differences:
        old = previous.get(sid) if previous_state.get(sid) == fingerprints[sid] else None
        if old and all(old[f] in CHOICES[f] for f in FIELDS):
            decisions[sid] = old
        else:
            # A partially entered adjudication is retained, but never treated as final.
            if old:
                for field in FIELDS:
                    if old[field] is not None and old[field] not in CHOICES[field]:
                        raise SandboxError(f"裁决表 {sid} 的 {field} 评分非法。")
            pending.append(sid)
        rows.append(entries[sid]["info"] + [first[sid][f] for f in FIELDS]
                    + [second[sid][f] for f in FIELDS]
                    + [old.get(f) if old else None for f in FIELDS]
                    + [old.get("notes", "") if old else ""])
    if differences:
        headers = INFO + [f"主{label}" for label in LABELS] + [f"副{label}" for label in LABELS] + [f"裁决{label}" for label in LABELS] + ["备注"]
        _workbook(adjudication_path, headers, rows, 12)
        _write_json(folder / f"{split}_adjudication_state.json", fingerprints)
    if pending:
        result.update(status="pending", disagreements=len(differences), unresolved=len(pending))
        invalidate_final()
        return result
    final = []
    for sid, entry in entries.items():
        scores = decisions.get(sid, first[sid])
        final.append({"task_id": entry["task_id"], **{f: scores[f] for f in FIELDS},
                      "score_id": sid, "notes": scores.get("notes", "")})
    final_path = folder / f"{split}_final.csv"
    with final_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["task_id"] + FIELDS + ["score_id", "notes"])
        writer.writeheader()
        writer.writerows(final)
    _write_json(folder / f"{split}_final_state.json", {
        "answer_snapshot": snapshot, "scores_sha256": hashlib.sha256(final_path.read_bytes()).hexdigest(),
        "questions_snapshot": state["questions_snapshot"],
        "agreement": result, "adjudication_inputs": fingerprints})
    result.update(status="complete", disagreements=len(differences), final=str(final_path))
    return result

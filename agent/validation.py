"""Step 7: check the final report against the computed evidence (no model).

Two kinds of checks:
1. Existence: every number, rule ID and date in the report appears in the evidence.
2. Meaning: key numbers sit next to the right label (difference, each status,
   Report A, Report B), and the stated cause agrees with the evidence judgement.
"""
from __future__ import annotations
import json
import re

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
CHUNK = re.compile(r"[A-Za-z_]+\.md::section_\d+")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
LIST_MARKER = re.compile(r"^\s*\d+\.\s", re.MULTILINE)
ALLOWED_CONSTANTS = {3.0}  # "stopped after the maximum of 3 attempts"

NUM = r"(\d{1,3}(?:,\d{3})+|\d+)"  # a number, no trailing comma

STATUSES = ["delivered", "shipped", "canceled", "unavailable",
            "invoiced", "processing", "created", "approved"]

CAUSE_WORDS = {
    "status_filter": ["status"],
    "date_range": ["date"],
    "duplicate_rows": ["duplicate", "counting method", "count(*)"],
    "status_then_date": ["status", "date"],
    "matching_settings": ["no discrepancy", "match", "identical"],
}
NOT_CONFIRMED = ["not confirmed", "insufficient", "cannot", "could not", "unable",
                 "not be determined", "not determined", "not possible", "unknown"]

def _as_dict(value):
    """Accept a dict, a Pydantic model, or None, and always return a dict."""
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, dict):
        return value
    return dict(value)

def _numbers(text: str) -> set[float]:
    found = set()
    for raw in NUMBER.findall(text):
        try:
            found.add(float(raw.replace(",", "").rstrip(".")))
        except ValueError:
            pass
    return found


def _num(raw: str) -> float:
    return float(raw.replace(",", "").rstrip("."))


def _show(n: float):
    return int(n) if n == int(n) else n


def _results(tool_results):
    for item in tool_results or []:
        out = item.get("result")
        if isinstance(out, dict):
            yield item.get("tool"), item.get("args") or {}, out


def _expected(intent: dict, tool_results: list) -> dict:
    """Collect, from the computed evidence, the values each label is allowed to have."""
    a = (intent or {}).get("report_a") or {}
    b = (intent or {}).get("report_b") or {}
    exp = {"difference": set(), "report_a": set(), "report_b": set(),
           "status": {s: set() for s in STATUSES}, "finding": set()}

    for key, rep in (("report_a", a), ("report_b", b)):
        if isinstance(rep.get("value"), (int, float)):
            exp[key].add(float(rep["value"]))
    if isinstance(a.get("value"), (int, float)) and isinstance(b.get("value"), (int, float)):
        exp["difference"].add(abs(float(a["value"]) - float(b["value"])))

    for tool, args, out in _results(tool_results):
        facts = out.get("facts") if isinstance(out.get("facts"), dict) else out
        if out.get("finding_code"):
            exp["finding"].add(out["finding_code"])
        for k in ("difference", "extra_duplicate_rows"):
            if isinstance(facts.get(k), (int, float)):
                exp["difference"].add(abs(float(facts[k])))
        for key in ("report_a", "report_b"):
            if isinstance(facts.get(f"{key}_count"), (int, float)):
                exp[key].add(float(facts[f"{key}_count"]))
        for s, n in (facts.get("excluded_by_status") or {}).items():
            if s in exp["status"]:
                exp["status"][s].add(float(n))
        if tool == "check_status_filter":
            st = args.get("status")
            if st in exp["status"] and isinstance(facts.get("filtered_orders"), (int, float)):
                exp["status"][st].add(float(facts["filtered_orders"]))
            for key, rep in (("report_a", a), ("report_b", b)):
                if rep.get("status") == "all" and isinstance(facts.get("all_orders"), (int, float)):
                    exp[key].add(float(facts["all_orders"]))
                if rep.get("status") == st and isinstance(facts.get("filtered_orders"), (int, float)):
                    exp[key].add(float(facts["filtered_orders"]))

    # A report's own count is also the count of its status.
    for key, rep in (("report_a", a), ("report_b", b)):
        if rep.get("status") in exp["status"]:
            exp["status"][rep["status"]] |= exp[key]
    return exp


def _section(report: str, name: str) -> str:
    m = re.search(rf"##\s*{name}\s*\n(.*?)(?=\n##\s|\Z)", report, re.S | re.I)
    return m.group(1) if m else ""


def _check_claims(text: str, report: str, exp: dict, evaluation: dict | None) -> list[str]:
    wrong = []

    def check(label, raw, allowed):
        if allowed and _num(raw) not in allowed:
            wrong.append(f"{label}: {raw} (expected {', '.join(str(_show(v)) for v in sorted(allowed))})")

    # Difference: the number right after "difference" must be a computed difference.
    for m in re.finditer(r"\b(difference|differ(?:s|ence)? by|gap)\b([^\d\n]{0,40}?)" + NUM, text, re.I):
        between = m.group(2).lower()
        if "report a" in between or "report b" in between:
            continue
        check("difference", m.group(3), exp["difference"])

    # Report A / Report B: the first number after the label.
    for key, label in (("report_a", "Report A"), ("report_b", "Report B")):
        for m in re.finditer(rf"\b{label}\b([^\d\n]{{0,25}}?)" + NUM, text):
            between = m.group(1).lower()
            if "report" in between or any(st in between for st in STATUSES):
                continue
            check(label, m.group(2), exp[key])

    # Each status: "shipped (74)", "shipped: 74", "74 shipped".
    for s in STATUSES:
        allowed = exp["status"][s]
        if not allowed:
            continue
        for m in re.finditer(rf"\b{s}\b\W{{0,3}}(?:orders?\W{{0,3}})?" + NUM, text, re.I):
            check(s, m.group(1), allowed)
        for m in re.finditer(NUM + rf"\s+{s}\b", text, re.I):
            check(s, m.group(1), allowed)

    # Cause: must agree with the evidence judgement.
    if evaluation:
        cause_text = _section(report, "Most likely cause").lower()
        status = evaluation.get("evidence_status")
        if status == "sufficient":
            codes = set(exp["finding"])
            stated = (evaluation.get("most_likely_cause") or "").lower()
            for code in CAUSE_WORDS:
                if code in stated or code.replace("_", " ") in stated:
                    codes.add(code)
            for code in codes:
                words = CAUSE_WORDS.get(code, [])
                if words and not any(w in cause_text for w in words):
                    wrong.append(f"cause: report does not state the confirmed cause ({code})")
        elif status in ("insufficient", "more_checks_needed"):
            if cause_text and not any(w in cause_text for w in NOT_CONFIRMED):
                wrong.append("cause: evidence is not sufficient, but the report states a cause")
    return wrong


def validate_report(report: str, intent: dict, tool_results: list, rag_context: str = "",
                    evaluation: dict | None = None) -> dict:
    """Every number, rule ID and date must come from the evidence, and key numbers must mean the right thing."""
    report = report or ""
    intent = _as_dict(intent)
    evaluation = _as_dict(evaluation) if evaluation is not None else None
    tool_results = [_as_dict(r) for r in (tool_results or [])]
    evidence = json.dumps(intent, default=str) + json.dumps(tool_results, default=str) + (rag_context or "")

    allowed_refs = set(CHUNK.findall(evidence))
    allowed_dates = set(DATE.findall(evidence))
    allowed_numbers = _numbers(evidence) | ALLOWED_CONSTANTS

    cited_refs = set(CHUNK.findall(report))
    cited_dates = set(DATE.findall(report))
    text = LIST_MARKER.sub(" ", CHUNK.sub(" ", DATE.sub(" ", report)))
    cited_numbers = _numbers(text)

    unknown_numbers = sorted(_show(n) for n in cited_numbers - allowed_numbers)
    unknown_refs = sorted(cited_refs - allowed_refs)
    unknown_dates = sorted(cited_dates - allowed_dates)
    wrong_claims = _check_claims(text, report, _expected(intent, tool_results), evaluation)

    return {
        "valid": not (unknown_numbers or unknown_refs or unknown_dates or wrong_claims),
        "unknown_numbers": unknown_numbers,
        "unknown_references": unknown_refs,
        "unknown_dates": unknown_dates,
        "wrong_claims": wrong_claims,
    }
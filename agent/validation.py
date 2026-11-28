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
                 "not be determined", "not determined", "not possible", "unknown",
                 "not enough", "unclear", "inconclusive", "unexplained", "not explained",
                 "no cause", "undetermined"]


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


FAILED_STATUSES = {"needs_context", "conflicting_evidence", "unsupported_comparison",
                   "missing_or_changed_reference", "invalid_input"}


def _succeeded(item) -> bool:
    """A check counts only if it returned a result with no error and no failure status."""
    out = item.get("result")
    return (isinstance(out, dict) and "error" not in item and "error" not in out
            and out.get("status") not in FAILED_STATUSES)


def _results(tool_results):
    """Successful checks only: a failed check is never a source of numbers or causes."""
    for item in tool_results or []:
        if _succeeded(item):
            yield item.get("tool"), item.get("args") or {}, item["result"]


def _expected(intent: dict, tool_results: list) -> dict:
    """Collect, from the computed evidence, the values each label is allowed to have."""
    a = (intent or {}).get("report_a") or {}
    b = (intent or {}).get("report_b") or {}
    exp = {"difference": set(), "status_part": set(), "date_part": set(),
           "duplicate_rows": set(), "report_a": set(), "report_b": set(),
           "status": {s: set() for s in STATUSES}, "finding": set(),
           "only_in": {"report_a": set(), "report_b": set()}}

    for key, rep in (("report_a", a), ("report_b", b)):
        if isinstance(rep.get("value"), (int, float)):
            exp[key].add(float(rep["value"]))
    if isinstance(a.get("value"), (int, float)) and isinstance(b.get("value"), (int, float)):
        exp["difference"].add(abs(float(a["value"]) - float(b["value"])))

    for tool, args, out in _results(tool_results):
        facts = out.get("facts") if isinstance(out.get("facts"), dict) else out
        verified = tool == "verify_discrepancy" and out.get("status") == "verified"
        if verified and out.get("finding_code"):
            exp["finding"].add(out["finding_code"])
        if isinstance(facts.get("difference"), (int, float)):
            diff = abs(float(facts["difference"]))
            exp["difference"].add(diff)
            if tool == "check_status_filter":
                exp["status_part"].add(diff)
            elif tool == "check_date_range":
                exp["date_part"].add(diff)
        # For a combined cause, each part is kept apart from the total difference.
        if isinstance(facts.get("status_contribution"), (int, float)):
            exp["status_part"].add(abs(float(facts["status_contribution"])))
        if isinstance(facts.get("date_contribution"), (int, float)):
            exp["date_part"].add(abs(float(facts["date_contribution"])))
        if isinstance(facts.get("extra_duplicate_rows"), (int, float)):
            exp["duplicate_rows"].add(float(facts["extra_duplicate_rows"]))
        for key, rep in (("report_a", a), ("report_b", b)):
            if not isinstance(facts.get(f"{key}_count"), (int, float)):
                continue
            # check_date_range counts both periods with ONE status; that count is the
            # report's value only if the report uses the same status.
            if tool != "verify_discrepancy" and "status" in facts \
                    and (facts["status"] or "all") != (rep.get("status") or "all"):
                continue
            exp[key].add(float(facts[f"{key}_count"]))
        for key, field in (("report_a", "only_in_a"), ("report_b", "only_in_b")):
            if isinstance(facts.get(field), (int, float)):
                exp["only_in"][key].add(float(facts[field]))
        for s, n in (facts.get("excluded_by_status") or {}).items():
            if s in exp["status"]:
                exp["status"][s].add(float(n))
        if tool == "check_status_filter":
            st = args.get("status")
            if st in exp["status"] and isinstance(facts.get("filtered_orders"), (int, float)):
                exp["status"][st].add(float(facts["filtered_orders"]))
            for key, rep in (("report_a", a), ("report_b", b)):
                # The check's counts belong to a report only if it used that report's period.
                if args.get("start_date") and (args.get("start_date"), args.get("end_date")) \
                        != (rep.get("start_date"), rep.get("end_date_exclusive")):
                    continue
                if rep.get("status") == "all" and isinstance(facts.get("all_orders"), (int, float)):
                    exp[key].add(float(facts["all_orders"]))
                if rep.get("status") == st and isinstance(facts.get("filtered_orders"), (int, float)):
                    exp[key].add(float(facts["filtered_orders"]))

    exp["finding"] |= _basic_findings(a, b, tool_results)
    if "status_then_date" in exp["finding"]:
        # A basic check measures one part of a combined cause, never the total.
        totals = {abs(float(f["difference"])) for t, _, o in _results(tool_results)
                  if t == "verify_discrepancy" for f in [o.get("facts") or {}]
                  if isinstance(f.get("difference"), (int, float))}
        if isinstance(a.get("value"), (int, float)) and isinstance(b.get("value"), (int, float)):
            totals.add(abs(float(a["value"]) - float(b["value"])))
        exp["difference"] = totals

    # A report's own count is also the count of its status.
    for key, rep in (("report_a", a), ("report_b", b)):
        if rep.get("status") in exp["status"]:
            exp["status"][rep["status"]] |= exp[key]
    return exp


def _basic_findings(a: dict, b: dict, tool_results: list) -> set:
    """Causes that the successful basic checks confirm, worked out by code from the settings.

    A matching difference is not enough: when the user gave the report values, a check confirms
    a cause only if it reproduces BOTH values with each report's own period, status and counting
    method. If verify_discrepancy found that the computed counts do not reproduce the supplied
    counts (conflicting_evidence), no basic check can confirm a cause.
    """
    for item in tool_results or []:
        out = _as_dict(item.get("result")) if isinstance(item, dict) else {}
        if item.get("tool") == "verify_discrepancy" and out.get("status") == "conflicting_evidence":
            return set()
    found = set()
    va, vb = a.get("value"), b.get("value")
    given = isinstance(va, (int, float)) and isinstance(vb, (int, float))
    status_differs = a.get("status") != b.get("status")
    dates_differ = (a.get("start_date"), a.get("end_date_exclusive")) != (b.get("start_date"), b.get("end_date_exclusive"))
    counting_differs = a.get("counting_method") != b.get("counting_method")
    for tool, args, out in _results(tool_results):          # successful checks only
        diff = out.get("difference")
        has_diff = isinstance(diff, (int, float))
        if tool == "check_status_filter" and status_differs and not dates_differ and has_diff \
                and isinstance(out.get("filtered_orders"), (int, float)):
            # The check must use the reports' period.
            if args.get("start_date") and (args.get("start_date"), args.get("end_date")) \
                    != (a.get("start_date"), a.get("end_date_exclusive")):
                continue
            # The count of every status this check measured: its own status, the others, and all.
            counts = {k: v for k, v in (out.get("excluded_by_status") or {}).items()}
            counts[args.get("status")] = out["filtered_orders"]
            if isinstance(out.get("all_orders"), (int, float)):
                counts["all"] = out["all_orders"]
            reproduces_both = (given and a.get("status") in counts and b.get("status") in counts
                               and counts[a["status"]] == va and counts[b["status"]] == vb)
            if not given or reproduces_both:
                found.add("status_filter")
        elif tool == "check_date_range" and dates_differ and not status_differs and has_diff \
                and isinstance(out.get("report_a_count"), (int, float)):
            # The check must count with the reports' status.
            if "status" in out and (out["status"] or "all") != (a.get("status") or "all"):
                continue
            if not given or (out["report_a_count"] == va and out.get("report_b_count") == vb):
                found.add("date_range")
        elif tool == "check_duplicates" and counting_differs:
            extra = out.get("extra_duplicate_rows")
            if not (isinstance(extra, (int, float)) and extra > 0):
                continue
            # The COUNT(*) report must equal the table's rows, the other its unique orders.
            rows_value, unique_value = (va, vb) if a.get("counting_method") == "COUNT(*)" else (vb, va)
            if not given or (out.get("total_rows") == rows_value and out.get("unique_orders") == unique_value):
                found.add("duplicate_rows")
    return found


def _section(report: str, name: str) -> str:
    m = re.search(rf"##\s*{name}\s*\n(.*?)(?=\n##\s|\Z)", report, re.S | re.I)
    return m.group(1) if m else ""


CLAIM = re.compile(r"(?<!not )\b(caused by|due to|because of|result of|explained by|driven by)\b([^.,;\n]{0,60})")
CLAIM_WORDS = {"status_filter": ["status"], "date_range": ["date", "period"],
               "duplicate_rows": ["duplicate", "counting method", "count(*)"]}


def _claimed_causes(cause_text: str) -> set:
    """Causes the report states with phrases such as 'caused by' or 'due to'."""
    claimed = set()
    for m in CLAIM.finditer(cause_text):
        window = m.group(2)
        for code, words in CLAIM_WORDS.items():
            for w in words:
                # "the same date range" describes a shared setting, not a cause.
                if re.search(rf"(?<!same )(?<!identical ){re.escape(w)}", window):
                    claimed.add(code)
    return claimed

CHANGE_WORDS = ("exclude", "miss", "lose", "drop", "omit", "lack", "differ", "gap",
                "lower by", "higher by", "smaller by", "larger by", "short by")
def _check_claims(text: str, report: str, exp: dict, evaluation: dict | None) -> list[str]:
    wrong = []

    def check(label, raw, allowed):
        if allowed and _num(raw) not in allowed:
            wrong.append(f"{label}: {raw} (expected {', '.join(str(_show(v)) for v in sorted(allowed))})")

    # Difference: the number after "difference" must be the total difference, unless the
    # same sentence says it is the status part or the date part of a combined cause.
    for m in re.finditer(r"\b(difference|differ(?:s|ence)? by|gap)\b([^\d\n]{0,40}?)" + NUM, text, re.I):
        between = m.group(2).lower()
        if "report a" in between or "report b" in between:
            continue
        start = max(text.rfind(c, 0, m.start()) for c in (".", ",", ";", "\n", " and ")) + 1
        stop = min([i for i in (text.find(c, m.end()) for c in (".", ",", ";", "\n", " and ")) if i != -1]
                   or [len(text)])
        before = text[start:m.start()].lower() + " " + between + " " + text[m.end():stop].lower()
        names_whole = any(w in before for w in ("between the two reports", "total", "overall", "between report"))
        names_status = "status" in before and not names_whole
        names_date = any(w in before for w in ("date", "period")) and not names_whole
        if names_status and not names_date and exp["status_part"]:
            check("status part of the difference", m.group(3), exp["status_part"])
        elif names_date and not names_status and exp["date_part"]:
            check("date part of the difference", m.group(3), exp["date_part"])
        else:
            check("difference", m.group(3), exp["difference"])

    # Report A / Report B: the first number after the label.
    # "Report B excludes 251 orders" or "Report B has 251 fewer orders" states the change,
    # not the report's value, so that number is checked against the difference instead.
    changes = exp["difference"] | exp["status_part"] | exp["date_part"]
    for key, label in (("report_a", "Report A"), ("report_b", "Report B")):
        for m in re.finditer(rf"\b{label}\b([^\d\n]{{0,25}}?)" + NUM + r"(?:\s+(\w+))?", text):
            between = m.group(1).lower()
            if "report" in between or any(st in between for st in STATUSES):
                continue
            # "251 only in Report A, and 0 only in Report B": the 0 belongs to the next part.
            if re.search(r"\b(and|while|whereas|but)\b|;", between):
                continue
            before = text[max(0, m.start() - 15):m.start()].lower()
            after = (m.group(3) or "").lower()
            if "only" in between or "only in" in before:
                check(f"orders only in {label}", m.group(2), exp["only_in"][key])
            elif after in ("extra", "duplicate", "repeated"):
                check(f"duplicate rows in {label}", m.group(2), exp["duplicate_rows"])
            elif any(w in between for w in CHANGE_WORDS) or re.search(r"\bby\W*$", between) \
                    or after in ("fewer", "more", "less"):
                check(f"change in {label}", m.group(2), changes)
            else:
                check(label, m.group(2), exp[key])

    # Duplicate rows: "10 extra duplicate rows", "extra duplicate rows: 10".
    for m in re.finditer(NUM + r"\s+(?:extra|duplicate|repeated)(?:\s+duplicate)?\s+rows?\b", text, re.I):
        check("duplicate rows", m.group(1), exp["duplicate_rows"])
    for m in re.finditer(r"\b(?:extra|duplicate)(?:\s+duplicate)?\s+rows?\b\W{0,3}" + NUM, text, re.I):
        check("duplicate rows", m.group(1), exp["duplicate_rows"])

    # Each status: "shipped (74)", "shipped: 74", "74 shipped".
    for s in STATUSES:
        allowed = exp["status"][s]
        if not allowed:
            continue
        for m in re.finditer(rf"\b{s}\b\W{{0,3}}(?:orders?\W{{0,3}})?" + NUM, text, re.I):
            check(s, m.group(1), allowed)
        for m in re.finditer(NUM + rf"\s+{s}\b", text, re.I):
            check(s, m.group(1), allowed)

    # Cause: must agree with the computed evidence (never with the model's own conclusion).
    if evaluation:
        cause_text = _section(report, "Most likely cause").lower()
        status = evaluation.get("evidence_status")
        confirmed = set(exp["finding"])
        if "status_then_date" in confirmed:
            confirmed |= {"status_filter", "date_range"}
        if status == "sufficient":
            if not confirmed:
                wrong.append("cause: no cause is confirmed by the computed evidence")
            for code in exp["finding"]:
                words = CAUSE_WORDS.get(code, [])
                if words and not any(w in cause_text for w in words):
                    wrong.append(f"cause: report does not state the confirmed cause ({code})")
            for claimed in _claimed_causes(cause_text):
                if claimed not in confirmed:
                    wrong.append(f"cause: report claims {claimed}, which the computed evidence does not confirm")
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
    # The gap between the two reported values is computed here by code, so it counts as evidence.
    va = (intent.get("report_a") or {}).get("value")
    vb = (intent.get("report_b") or {}).get("value")
    if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
        allowed_numbers.add(abs(float(va) - float(vb)))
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
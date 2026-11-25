"""Step 7: check the final report against the computed evidence (no model)."""

import json
import re

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
CHUNK = re.compile(r"[A-Za-z_]+\.md::section_\d+")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
LIST_MARKER = re.compile(r"^\s*\d+\.\s", re.MULTILINE)
ALLOWED_CONSTANTS = {3.0}  # "stopped after the maximum of 3 attempts"


def _numbers(text: str) -> set[float]:
    found = set()
    for raw in NUMBER.findall(text):
        try:
            found.add(float(raw.replace(",", "").rstrip(".")))
        except ValueError:
            pass
    return found


def _show(n: float):
    return int(n) if n == int(n) else n


def validate_report(report: str, intent: dict, tool_results: list, rag_context: str = "") -> dict:
    """Every number, rule ID and date in the report must come from the evidence."""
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

    return {
        "valid": not (unknown_numbers or unknown_refs or unknown_dates),
        "unknown_numbers": unknown_numbers,
        "unknown_references": unknown_refs,
        "unknown_dates": unknown_dates,
    }
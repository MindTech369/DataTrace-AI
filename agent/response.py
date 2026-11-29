"""Evidence Reasoning and Final Response Generation."""
from __future__ import annotations
from agent.prompts import SYSTEM_PROMPT, EVIDENCE_PROMPT, REPORT_PROMPT
import json
import re
from typing import Literal, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.validation import validate_report, _succeeded

SECTIONS = ["Checks performed", "Evidence", "Most likely cause", "Limitations"]


class EvidenceEvaluation(BaseModel):
    evidence_status: Literal["sufficient", "insufficient", "more_checks_needed"] = Field(
        description="Whether the evidence confirms the cause")
    most_likely_cause: Optional[str] = Field(
        None, description="Short name of the cause, or empty if not confirmed")
    rules_used: list[str] = Field(
        default_factory=list,
        description="chunk_id values from the tool results, e.g. investigation_rules.md::section_2")
    reasoning: str = Field(
        description="One or two sentences explaining the judgement")


def _as_dict(value):
    """Accept a dict, a Pydantic model, or None, and always return a dict."""
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


def _inputs(intent, rag_context: str, tool_results: list) -> dict:
    return {
        "intent": json.dumps(_as_dict(intent), indent=2, default=str),
        "rag_context": rag_context or "",
        "tool_results": json.dumps(tool_results or [], indent=2, default=str),
    }


def _format_sections(text: str) -> str:
    """Make every section start with the same heading, '## <name>', on its own line.

    The model sometimes writes '**Evidence:**' or 'Evidence:' instead of '## Evidence'.
    The validator reads sections by their '## ' heading, so all forms become one.
    A sentence that merely starts with the word (e.g. 'Evidence shows ...') is left alone.
    """
    for name in SECTIONS:
        n = re.escape(name)
        forms = [
            rf"^[ \t]*#+[ \t]*\**[ \t]*{n}[ \t]*\**[ \t]*:?[ \t]*\**[ \t]*$",   # ## Evidence / ### **Evidence:**
            rf"^[ \t]*\*\*[ \t]*{n}[ \t]*:?[ \t]*\*\*[ \t]*:?[ \t]*",            # **Evidence:** text
            rf"^[ \t]*{n}[ \t]*:[ \t]*",                                       # Evidence: text
            rf"^[ \t]*{n}[ \t]*$",                                              # Evidence (alone on a line)
        ]
        for form in forms:
            text = re.sub(form, f"\n## {name}\n", text, flags=re.IGNORECASE | re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---------- Step 5: evidence judgement ----------

BASIC_CHECKS = {"check_status_filter", "check_date_range", "check_duplicates"}
NUMBER_MATCH_CAUSES = {"status_filter", "date_range", "duplicate_rows", "matching_settings"}


def _not_sufficient(evaluation, why: str):
    return evaluation.model_copy(update={
        "evidence_status": "more_checks_needed",
        "reasoning": f"Code rule: {why} " + evaluation.reasoning})


def _crosscheck(tool_results: list, evaluation: EvidenceEvaluation) -> EvidenceEvaluation:
    """Code rule: a verified result is sufficient only after a SUCCESSFUL independent basic check agrees.

    Also: when verify_discrepancy returned unsupported_comparison and no basic check has run yet,
    the investigation is not finished, so the judgement becomes more_checks_needed (never sufficient).
    """
    # Only checks that succeeded count; a failed check confirms nothing (same rule as validation.py).
    basic = [r for r in tool_results if r.get("tool") in BASIC_CHECKS and _succeeded(r)]
    verified = [r["result"] for r in tool_results
                if r.get("tool") == "verify_discrepancy" and isinstance(r.get("result"), dict)
                and r["result"].get("status") == "verified"]
    unsupported = any(r.get("tool") == "verify_discrepancy" and isinstance(r.get("result"), dict)
                      and r["result"].get("status") == "unsupported_comparison" for r in tool_results)
    if unsupported and not verified and not basic and evaluation.evidence_status in ("sufficient", "insufficient"):
        return _not_sufficient(evaluation, "verify_discrepancy returned unsupported_comparison and no basic check has run yet.")
    if evaluation.evidence_status != "sufficient":
        return evaluation
    if not verified:
        return evaluation
    if not basic:
        return _not_sufficient(evaluation, "the verified result needs a successful independent basic check.")

    v = verified[-1]
    code = v.get("finding_code")
    target = (v.get("facts") or {}).get("difference")

    if code == "status_then_date":
        tools = {r["tool"] for r in basic}
        if not {"check_status_filter", "check_date_range"} <= tools:
            return _not_sufficient(evaluation, "a combined cause needs both a status check and a date-range check.")
        return evaluation

    if code in NUMBER_MATCH_CAUSES and target is not None:
        for r in basic:
            out = r["result"]
            if isinstance(out.get("difference"), (int, float)) and abs(out["difference"]) == abs(target):
                return evaluation
            # Duplicate rows are counted over the whole table, so they must cover the difference.
            if code == "duplicate_rows" and isinstance(out.get("extra_duplicate_rows"), (int, float)) \
                    and out["extra_duplicate_rows"] >= abs(target) > 0:
                return evaluation
        return _not_sufficient(evaluation, f"no successful basic check reproduces the verified difference ({target}).")
    return evaluation


def evaluate_evidence(intent, rag_context: str, tool_results: list[dict]) -> EvidenceEvaluation:
    """Judge whether the evidence explains the discrepancy. Does not write the report."""
    tool_results = tool_results or []
    # Code rule: with required information missing, nothing was checked; ask the user.
    missing = _as_dict(intent).get("missing_info") or []
    if missing:
        return EvidenceEvaluation(
            evidence_status="insufficient", most_likely_cause=None, rules_used=[],
            reasoning="Code rule: the investigation needs this information from the user first: "
                      + "; ".join(missing))
    llm = get_llm().with_structured_output(EvidenceEvaluation)
    result = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=EVIDENCE_PROMPT.format(**_inputs(intent, rag_context, tool_results))),
    ])
    return _crosscheck(tool_results, result)


# ---------- Step 6 + 7: report writing and code validation ----------

def write_response(intent, rag_context: str, tool_results: list[dict],
                   evaluation, stop_reason: str = "completed") -> str:
    """Write the final report, using the evidence judgement and the reason the investigation stopped."""
    reply = get_llm().invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=REPORT_PROMPT.format(
            **_inputs(intent, rag_context, tool_results),
            evaluation=json.dumps(_as_dict(evaluation), indent=2, default=str),
            stop_reason=stop_reason or "completed",
        )),
    ])
    return _format_sections(reply.text)


def _fallback_report(tool_results: list, validation: dict) -> str:
    """Built by code only, from the computed results. States no cause."""
    lines = ["## Checks performed"]
    for item in tool_results:
        lines.append(f"- {item.get('tool')}")

    lines += ["", "## Evidence"]
    for item in tool_results:
        if "error" in item:
            continue
        out = item.get("result")
        if isinstance(out, dict):
            out = {k: v for k, v in out.items() if k not in ("references", "repeated_order_ids")}
        elif isinstance(out, list):
            out = [r.get("chunk_id") for r in out if isinstance(r, dict)]
        lines.append(f"- {item.get('tool')}: {json.dumps(out, default=str)}")

    lines += [
        "",
        "## Most likely cause",
        "- The written explanation could not be verified against the computed evidence, so no cause is stated. The computed results are shown above.",
        "",
        "## Limitations",
        "- The model's report contained numbers, rule references, dates, or a cause that did not match the computed evidence, so it was rejected.",
    ]
    for item in tool_results:
        if "error" in item:
            lines.append(f"- {item.get('tool')} failed: {item['error']}")
    return "\n".join(lines)


def write_checked_response(intent, rag_context, tool_results, evaluation,
                           stop_reason="completed", max_attempts=2) -> dict:
    """Step 6 + Step 7: write the report, check it with code, fall back if it fails twice.

    intent and evaluation can be dicts or the Pydantic objects the earlier steps return.
    """
    intent = _as_dict(intent)
    evaluation = _as_dict(evaluation)
    tool_results = tool_results or []
    validation = {}
    for attempt in range(1, max_attempts + 1):
        report = write_response(intent, rag_context, tool_results, evaluation, stop_reason)
        validation = validate_report(report, intent, tool_results, rag_context, evaluation)
        if validation["valid"]:
            return {"report": report, "source": "model", "validation": validation, "attempts": attempt}
    return {
        "report": _fallback_report(tool_results, validation),
        "source": "fallback",
        "validation": validation,
        "attempts": max_attempts,
    }
"""Evidence Reasoning and Final Response Generation."""
from __future__ import annotations
import json
import re
from typing import Literal, Optional
from agent.validation import validate_report

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, EVIDENCE_PROMPT, REPORT_PROMPT

SECTIONS = ["Checks performed", "Evidence", "Most likely cause", "Limitations"]


class EvidenceEvaluation(BaseModel):
    evidence_status: Literal["sufficient", "insufficient", "more_checks_needed"] = Field(
        description="Whether the evidence confirms the cause")
    most_likely_cause: Optional[str] = Field(
        None, description="Short name of the cause, or empty if not confirmed")
    rules_used: list[str] = Field(
        default_factory=list, description="Rule IDs or document sections used, e.g. RULE-01")
    reasoning: str = Field(
        description="One or two sentences explaining the judgement")


def _inputs(intent: dict, rag_context: str, tool_results: list[dict]) -> dict:
    return {
        "intent": json.dumps(intent, indent=2),
        "rag_context": rag_context,
        "tool_results": json.dumps(tool_results, indent=2, default=str),
    }


def _format_sections(text: str) -> str:
    """Put each report section on its own line."""
    for name in SECTIONS:
        text = re.sub(rf"\s*\**{name}:\**\s*", f"\n\n**{name}:** ", text)
    return text.strip()


def evaluate_evidence(intent: dict, rag_context: str, tool_results: list[dict]) -> EvidenceEvaluation:
    """Judge whether the evidence explains the discrepancy. Does not write the report."""
    llm = get_llm().with_structured_output(EvidenceEvaluation)
    result = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=EVIDENCE_PROMPT.format(**_inputs(intent, rag_context, tool_results))),
    ])
    return _crosscheck(tool_results, result)
BASIC_CHECKS = {"check_status_filter", "check_date_range", "check_duplicates"}
SINGLE_CAUSES = {"status_filter", "date_range", "duplicate_rows"}


def _crosscheck(tool_results: list, evaluation: EvidenceEvaluation) -> EvidenceEvaluation:
    """Code rule: a verified result is sufficient only after an independent basic check agrees."""
    if evaluation.evidence_status != "sufficient":
        return evaluation
    verified = [r["result"] for r in tool_results
                if r.get("tool") == "verify_discrepancy" and isinstance(r.get("result"), dict)
                and r["result"].get("status") == "verified"]
    if not verified:
        return evaluation
    basic = [r for r in tool_results if r.get("tool") in BASIC_CHECKS]
    if not basic:
        return evaluation.model_copy(update={
            "evidence_status": "more_checks_needed",
            "reasoning": "Code rule: the verified result needs an independent basic check. " + evaluation.reasoning})
    v = verified[-1]
    if v.get("finding_code") in SINGLE_CAUSES:
        target = v.get("facts", {}).get("difference")
        diffs = []
        for r in basic:
            out = r.get("result")
            if isinstance(out, dict):
                for k in ("difference", "extra_duplicate_rows"):
                    if isinstance(out.get(k), (int, float)):
                        diffs.append(abs(out[k]))
        if diffs and target is not None and abs(target) not in diffs:
            return evaluation.model_copy(update={
                "evidence_status": "more_checks_needed",
                "reasoning": f"Code rule: the basic checks do not reproduce the verified difference ({target}). " + evaluation.reasoning})
    return evaluation


def write_response(intent: dict, rag_context: str, tool_results: list[dict],
                   evaluation: dict, stop_reason: str = "completed") -> str:
    """Write the final report, using the evidence judgement and the reason the investigation stopped."""
    reply = get_llm().invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=REPORT_PROMPT.format(
            **_inputs(intent, rag_context, tool_results),
            evaluation=json.dumps(evaluation, indent=2),
            stop_reason=stop_reason,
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
        lines.append(f"- {item.get('tool')}: {json.dumps(out)}")

    lines += [
        "",
        "## Most likely cause",
        "- The written explanation could not be verified against the computed evidence, so no cause is stated. The computed results are shown above.",
        "",
        "## Limitations",
        "- The model's report contained numbers, rule references, or dates that were not found in the computed evidence, so it was rejected.",
    ]
    for item in tool_results:
        if "error" in item:
            lines.append(f"- {item.get('tool')} failed: {item['error']}")
    return "\n".join(lines)


def write_checked_response(intent, rag_context, tool_results, evaluation: dict,
                           stop_reason="completed", max_attempts=2) -> dict:
    """Step 6 + Step 7: write the report, check it with code, fall back if it fails twice."""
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
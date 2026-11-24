"""Evidence Reasoning and Final Response Generation."""

import json
import re
from typing import Literal, Optional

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
    return llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=EVIDENCE_PROMPT.format(**_inputs(intent, rag_context, tool_results))),
    ])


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
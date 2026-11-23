"""Evidence Reasoning and Final Response Generation."""

import json
from typing import Literal, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, RESPONSE_PROMPT
import re


class InvestigationResult(BaseModel):
    evidence_status: Literal["sufficient", "insufficient", "more_checks_needed"] = Field(
        description="Whether the evidence confirms the cause")
    most_likely_cause: Optional[str] = Field(
        None, description="Short name of the cause, or empty if not confirmed")
    rules_used: list[str] = Field(
        default_factory=list, description="Rule IDs or document sections used, e.g. RULE-01")
    final_response: str = Field(
        description="The report for the user, with the four sections")


SECTIONS = ["Checks performed", "Evidence", "Most likely cause", "Limitations"]


def _format_sections(text: str) -> str:
    """Put each report section on its own line."""
    for name in SECTIONS:
        text = re.sub(rf"\s*\**{name}:\**\s*", f"\n\n**{name}:** ", text)
    return text.strip()


def write_response(intent: dict, rag_context: str, tool_results: list[dict]) -> InvestigationResult:
    """Judge the evidence and write the final report for the user."""
    llm = get_llm().with_structured_output(InvestigationResult)
    result = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=RESPONSE_PROMPT.format(
            intent=json.dumps(intent, indent=2),
            rag_context=rag_context,
            tool_results=json.dumps(tool_results, indent=2, default=str),
        )),
    ])
    result.final_response = _format_sections(result.final_response)
    return result
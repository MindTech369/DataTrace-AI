"""User Intent Understanding and KPI Identification."""

from typing import Literal, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from agent.llm import get_llm
from agent.prompts import SYSTEM_PROMPT, INTENT_PROMPT, wrap_user_input


class ReportSettings(BaseModel):
    value: Optional[float] = Field(None, description="KPI value shown in the report")
    status: Optional[str] = Field(None, description="Order status filter used by the report")
    start_date: Optional[str] = Field(None, description="Start date, YYYY-MM-DD")
    end_date_exclusive: Optional[str] = Field(None, description="End date (exclusive), YYYY-MM-DD")
    counting_method: Optional[Literal["COUNT(*)", "COUNT(DISTINCT order_id)"]] = None


class IntentResult(BaseModel):
    kpi: Optional[str] = Field(None, description="Known KPI ID, or empty if unknown")
    report_a: ReportSettings
    report_b: ReportSettings
    source_table: Optional[Literal["orders", "orders_duplicate_test"]] = None
    same_database_state: Optional[bool] = None
    missing_info: list[str] = Field(default_factory=list, description="Important details the user did not give")
    assumptions: list[str] = Field(default_factory=list, description="Details inferred from context, not stated explicitly")

def understand_request(user_message: str) -> IntentResult:
    """Turn the user's message into structured investigation details."""
    llm = get_llm().with_structured_output(IntentResult)
    return llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=INTENT_PROMPT.format(user_input=wrap_user_input(user_message))),
    ])
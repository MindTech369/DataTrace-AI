"""User Intent Understanding and KPI Identification."""
from __future__ import annotations

import re
from datetime import date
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


ALLOWED_STATUSES = {"all", "delivered", "shipped", "canceled", "unavailable",
                    "invoiced", "processing", "created", "approved"}
STATUS_ALIASES = {"all statuses": "all", "any": "all", "cancelled": "canceled"}
DATE_FORMAT = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_date(value: str) -> bool:
    if not DATE_FORMAT.match(value or ""):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _require_settings(result: IntentResult) -> IntentResult:
    """Code rule, applied after the model: never pass an unknown or invalid setting to a tool.

    - A required setting that is empty or invalid goes into missing_info, so the agent asks the user.
    - The two settings that have a safe default get it here, written into assumptions.
    """
    missing = list(result.missing_info)
    assumptions = list(result.assumptions)
    reports = {}

    def need(key: str, detail: str = ""):
        plain = key.replace("_", " ").replace(".", " ").lower()
        if not any(plain in m.replace("_", " ").replace(".", " ").lower() for m in missing):
            missing.append(key + (f" ({detail})" if detail else ""))

    if not result.kpi:
        need("kpi")
    if result.same_database_state is None:
        need("same_database_state")
    elif result.same_database_state is False:
        need("same_database_state", "the data changed between the reports; run both reports on the same data")

    for key in ("report_a", "report_b"):
        s = getattr(result, key)
        update = {}
        status = (s.status or "").strip().lower()
        status = STATUS_ALIASES.get(status, status)
        if not status:
            need(f"{key}.status")
        elif status not in ALLOWED_STATUSES:
            need(f"{key}.status", f"unsupported value: {s.status}")
        else:
            update["status"] = status
        for field in ("start_date", "end_date_exclusive"):
            value = getattr(s, field)
            if not value:
                need(f"{key}.{field}")
            elif not _is_date(value):
                need(f"{key}.{field}", f"not a valid YYYY-MM-DD date: {value}")
        if s.start_date and s.end_date_exclusive and _is_date(s.start_date) \
                and _is_date(s.end_date_exclusive) and s.start_date >= s.end_date_exclusive:
            need(f"{key}.end_date_exclusive", "must be after the start date")
        if s.counting_method is None:
            update["counting_method"] = "COUNT(DISTINCT order_id)"
            assumptions.append(f"{key} counting method set to COUNT(DISTINCT order_id), the KPI definition")
        reports[key] = s.model_copy(update=update)

    table = result.source_table
    if table is None:
        table = "orders"
        assumptions.append("source table set to orders")

    return result.model_copy(update={**reports, "source_table": table,
                                     "missing_info": missing, "assumptions": assumptions})


def understand_request(user_message: str) -> IntentResult:
    """Turn the user's message into structured investigation details."""
    llm = get_llm().with_structured_output(IntentResult)
    result = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=INTENT_PROMPT.format(user_input=wrap_user_input(user_message))),
    ])
    return _require_settings(result)
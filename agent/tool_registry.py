"""Data-check tools the agent can call (wrappers around tools/data_tools.py)."""

import sqlite3
from pathlib import Path

from langchain_core.tools import tool

from tools.data_tools import (
    check_status_filter_sql,
    check_date_range_sql,
    check_duplicates_sql,
)
from typing import Literal, Optional
from tools.investigation import (
    open_read_only, MissingContext, UnsupportedComparison, EvidenceConflict,
)
from rag.rag_answer import prepare_investigation, load_retriever, KnowledgeMismatch

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "datatrace.db"


def _connect():
    """Open the database in read-only mode."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _status(value):
    """Convert 'all' (or empty) to None, which the data tools treat as all statuses."""
    return None if value in (None, "", "all") else value


@tool
def check_status_filter(start_date: str, end_date: str, status: str = "delivered") -> dict:
    """Compare the count of all orders with the count of orders that have one status,
    for the same period. Use this when the two reports may use different status filters.
    Dates use YYYY-MM-DD and end_date is exclusive."""
    with _connect() as conn:
        return check_status_filter_sql(conn, start_date, end_date, status)


@tool
def check_date_range(start_a: str, end_a: str, start_b: str, end_b: str, status: str = "delivered") -> dict:
    """Compare order counts for two different periods with the same status filter.
    Use this when the two reports may use different date ranges.
    Use status 'all' for all statuses. Dates use YYYY-MM-DD and end dates are exclusive."""
    with _connect() as conn:
        return check_date_range_sql(conn, start_a, end_a, start_b, end_b, _status(status))


@tool
def check_duplicates(table_name: str = "orders") -> dict:
    """Check whether the same order ID appears more than once in a table.
    Use this when one report may count some orders more than once.
    Allowed tables: 'orders' and 'orders_duplicate_test'."""
    with _connect() as conn:
        return check_duplicates_sql(conn, table_name)

Method = Literal["COUNT(*)", "COUNT(DISTINCT order_id)"]
Table = Literal["orders", "orders_duplicate_test"]
@tool
def verify_discrepancy(
    question: str,
    source_table: Table,
    same_database_state: bool,
    a_start_date: str,
    a_end_date_exclusive: str,
    a_status: str,
    a_counting_method: Method,
    b_start_date: str,
    b_end_date_exclusive: str,
    b_status: str,
    b_counting_method: Method,
    a_reported_count: Optional[int] = None,
    b_reported_count: Optional[int] = None,
) -> dict:
    """Verified check. Use this FIRST.
    Compares two reports using their full settings, identifies the cause
    (status_filter, date_range, duplicate_rows, status_then_date, matching_settings),
    and returns computed facts and the required rule references.
    status values: verified, needs_context, conflicting_evidence,
    unsupported_comparison, missing_or_changed_reference, invalid_input."""
    # TF-IDF retrieval matches words, so code adds the words of the rule each difference needs.
    differences = []
    if a_status != b_status:
        differences.append("status filter, excluded order statuses")
    if (a_start_date, a_end_date_exclusive) != (b_start_date, b_end_date_exclusive):
        differences.append("date range, period")
    if a_counting_method != b_counting_method:
        differences.append("duplicate orders, repeated order IDs inflate row counts")
    if differences:
        question = f"{question} The reports differ in: {', '.join(differences)}."
    else:
        question = f"{question} The reports use the same settings: same status filter, same date range."
    request = {
        "question": question,
        "source_table": source_table,
        "date_field": "order_purchase_timestamp",
        "same_database_state": same_database_state,
        "report_a": {
            "start_date": a_start_date,
            "end_date_exclusive": a_end_date_exclusive,
            "status": a_status,
            "counting_method": a_counting_method,
        },
        "report_b": {
            "start_date": b_start_date,
            "end_date_exclusive": b_end_date_exclusive,
            "status": b_status,
            "counting_method": b_counting_method,
        },
    }
    if a_reported_count is not None and b_reported_count is not None:
        request["reported_counts"] = {
            "report_a": int(a_reported_count),
            "report_b": int(b_reported_count),
        }

    conn = open_read_only(DB_PATH)
    try:
        prepared = prepare_investigation(conn, request).as_dict()
    except MissingContext as e:
        return {"status": "needs_context", "reason": str(e)}
    except EvidenceConflict as e:
        return {"status": "conflicting_evidence", "reason": str(e)}
    except UnsupportedComparison as e:
        return {"status": "unsupported_comparison", "reason": str(e)}
    except KnowledgeMismatch as e:
        return {"status": "missing_or_changed_reference", "reason": str(e)}
    except ValueError as e:
        return {"status": "invalid_input", "reason": str(e)}
    finally:
        conn.close()

    evidence = prepared["evidence"]
    return {
        "status": "verified",
        "finding_code": evidence["finding_code"],
        "facts": evidence["facts"],
        "reference_ids": prepared["expected_contract"]["reference_ids"],
        "references": [
            {"chunk_id": r["chunk_id"], "text": r["text"]}
            for r in prepared["references"]
        ],
    }
@tool
def retrieve_rules(question: str) -> list:
    """Retrieve KPI definitions and investigation rules relevant to the question.
    Use when verify_discrepancy cannot explain the case."""
    retriever = load_retriever()
    return [
        {"chunk_id": r["chunk_id"], "text": r["text"]}
        for r in retriever.retrieve(question, top_k=3)
    ]


TOOLS = [verify_discrepancy, retrieve_rules, check_status_filter, check_date_range, check_duplicates]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
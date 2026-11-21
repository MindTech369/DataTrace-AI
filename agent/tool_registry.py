"""Data-check tools the agent can call (wrappers around tools/data_tools.py)."""

import sqlite3
from pathlib import Path

from langchain_core.tools import tool

from tools.data_tools import (
    check_status_filter_sql,
    check_date_range_sql,
    check_duplicates_sql,
)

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


TOOLS = [check_status_filter, check_date_range, check_duplicates]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
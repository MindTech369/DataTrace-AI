import pandas as pd
import re
from datetime import datetime


VALID_STATUSES = {
    "delivered", "shipped", "canceled", "unavailable",
    "invoiced", "processing", "created", "approved"
}


def validate_inputs(start_date, end_date, status=None):
    parsed_dates = []

    for name, value in [
        ("start_date", start_date),
        ("end_date", end_date)
    ]:
        if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value
        ):
            raise ValueError(f"{name} must use YYYY-MM-DD format.")

        try:
            parsed_dates.append(datetime.strptime(value, "%Y-%m-%d"))
        except ValueError:
            raise ValueError(f"{name} is not a valid calendar date.") from None

    if parsed_dates[0] >= parsed_dates[1]:
        raise ValueError("start_date must be earlier than end_date.")

    if status is not None:
        if not isinstance(status, str) or status not in VALID_STATUSES:
            raise ValueError(f"Unsupported order status: {status}")

    return start_date, end_date, status


def count_orders_sql(conn, start_date, end_date, status=None):
    start_date, end_date, status = validate_inputs(
        start_date, end_date, status
    )

    query = """
    SELECT COUNT(DISTINCT order_id) AS order_count
    FROM orders
    WHERE order_purchase_timestamp >= ?
      AND order_purchase_timestamp < ?
    """

    params = [start_date, end_date]

    if status is not None:
        query += " AND order_status = ?"
        params.append(status)

    result = pd.read_sql_query(query, conn, params=params)

    return int(result.loc[0, "order_count"])


def check_status_filter_sql(
    conn, start_date, end_date, status="delivered"
):
    validate_inputs(start_date, end_date, status)

    if status is None:
        raise ValueError("A specific status is required for comparison.")

    all_count = count_orders_sql(conn, start_date, end_date)
    filtered_count = count_orders_sql(
        conn, start_date, end_date, status
    )

    query = """
    SELECT
        order_status,
        COUNT(DISTINCT order_id) AS order_count
    FROM orders
    WHERE order_purchase_timestamp >= ?
      AND order_purchase_timestamp < ?
      AND order_status != ?
    GROUP BY order_status
    ORDER BY order_count DESC;
    """

    evidence = pd.read_sql_query(
        query,
        conn,
        params=[start_date, end_date, status]
    )

    return {
        "all_orders": all_count,
        "filtered_orders": filtered_count,
        "difference": all_count - filtered_count,
        "excluded_by_status": {
            row["order_status"]: int(row["order_count"])
            for _, row in evidence.iterrows()
        }
    }


def check_date_range_sql(
    conn, start_a, end_a, start_b, end_b, status="delivered"
):
    validate_inputs(start_a, end_a, status)
    validate_inputs(start_b, end_b, status)

    count_a = count_orders_sql(conn, start_a, end_a, status)
    count_b = count_orders_sql(conn, start_b, end_b, status)

    return {
        "report_a_period": {
            "start": start_a,
            "end_exclusive": end_a
        },
        "report_b_period": {
            "start": start_b,
            "end_exclusive": end_b
        },
        "status": status,
        "report_a_count": count_a,
        "report_b_count": count_b,
        "difference": count_a - count_b
    }


def check_duplicates_sql(conn, table_name="orders"):
    allowed_tables = {"orders", "orders_duplicate_test"}

    if table_name not in allowed_tables:
        raise ValueError("Unsupported table name")

    summary_query = f"""
    SELECT
        COUNT(*) AS total_rows,
        COUNT(DISTINCT order_id) AS unique_orders,
        COUNT(order_id) - COUNT(DISTINCT order_id)
            AS extra_duplicate_rows
    FROM {table_name};
    """

    evidence_query = f"""
    SELECT order_id
    FROM {table_name}
    WHERE order_id IS NOT NULL
    GROUP BY order_id
    HAVING COUNT(*) > 1
    ORDER BY order_id;
    """

    summary = pd.read_sql_query(summary_query, conn).iloc[0]
    evidence = pd.read_sql_query(evidence_query, conn)

    return {
        "total_rows": int(summary["total_rows"]),
        "unique_orders": int(summary["unique_orders"]),
        "extra_duplicate_rows": int(summary["extra_duplicate_rows"]),
        "repeated_order_ids": evidence["order_id"].tolist()
    }

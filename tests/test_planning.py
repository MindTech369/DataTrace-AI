"""Test Investigation Planning + Tool Calling on the three scenarios."""

import json

from agent.planning import plan_investigation, run_checks

JAN = {"start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"}

CASES = {
    "1. Status filter (expected: verify_discrepancy -> verified, status_filter, difference 200)": {
        "kpi": "delivered_order_count",
        "report_a": {"value": 7269, "status": "all", "counting_method": "COUNT(DISTINCT order_id)", **JAN},
        "report_b": {"value": 7069, "status": "delivered", "counting_method": "COUNT(DISTINCT order_id)", **JAN},
        "source_table": "orders",
        "same_database_state": True,
        "missing_info": [], "assumptions": [],
    },
    "2. Date range (expected: verify_discrepancy -> verified, date_range, difference 251)": {
        "kpi": "delivered_order_count",
        "report_a": {"value": 7069, "status": "delivered", "counting_method": "COUNT(DISTINCT order_id)", **JAN},
        "report_b": {"value": 6818, "status": "delivered", "counting_method": "COUNT(DISTINCT order_id)",
                     "start_date": "2018-01-01", "end_date_exclusive": "2018-01-31"},
        "source_table": "orders",
        "same_database_state": True,
        "missing_info": [], "assumptions": [],
    },
    "3. Row count vs unique count (expected: verify_discrepancy -> duplicate_rows or conflicting_evidence)": {
        "kpi": "delivered_order_count",
        "report_a": {"value": 7079, "status": "delivered", "counting_method": "COUNT(*)", **JAN},
        "report_b": {"value": 7069, "status": "delivered", "counting_method": "COUNT(DISTINCT order_id)", **JAN},
        "source_table": "orders",
        "same_database_state": True,
        "missing_info": [], "assumptions": [],
    },
}

for name, intent in CASES.items():
    print("=" * 70)
    print(name)
    calls = plan_investigation(intent)
    print("\nModel chose:")
    for call in calls:
        print(f"  - {call['name']}({call['args']})")
    print("\nResults:")
    print(json.dumps(run_checks(calls), indent=2)[:1500])
"""Test that the second planning attempt chooses basic checks."""

import json
from agent.planning import plan_investigation, run_checks

JAN = {"start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"}
DISTINCT = "COUNT(DISTINCT order_id)"

CASES = {
    "A. shipped vs canceled (attempt 1: unsupported -> attempt 2: check_status_filter x2 + retrieve_rules)": {
        "kpi": "delivered_order_count",
        "report_a": {"value": None, "status": "shipped", "counting_method": DISTINCT, **JAN},
        "report_b": {"value": None, "status": "canceled", "counting_method": DISTINCT, **JAN},
        "source_table": "orders", "same_database_state": True,
        "missing_info": [], "assumptions": [],
    },
    "B. COUNT(*) 7,079 vs 7,069 (attempt 1: conflicting -> attempt 2: check_duplicates + check_date_range)": {
        "kpi": "delivered_order_count",
        "report_a": {"value": 7079, "status": "delivered", "counting_method": "COUNT(*)", **JAN},
        "report_b": {"value": 7069, "status": "delivered", "counting_method": DISTINCT, **JAN},
        "source_table": "orders", "same_database_state": True,
        "missing_info": [], "assumptions": [],
    },
}

for name, intent in CASES.items():
    print("=" * 70)
    print(name)
    results = []
    for attempt in (1, 2):
        calls = plan_investigation(intent, previous_tool_results=results)
        print(f"\nAttempt {attempt} chose:", [c["name"] for c in calls])
        new = run_checks(calls)
        for r in new:
            out = r.get("result", r.get("error"))
            if isinstance(out, dict):
                out = {k: v for k, v in out.items() if k not in ("references", "repeated_order_ids")}
            print(f"  {r['tool']} -> {json.dumps(out)[:300]}")
        results += new
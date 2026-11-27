import json
from agent.tool_registry import verify_discrepancy, retrieve_rules

BASE = {
    "question": "Why do the two January 2018 order counts differ?",
    "source_table": "orders",
    "same_database_state": True,
    "a_start_date": "2018-01-01", "a_end_date_exclusive": "2018-02-01",
    "b_start_date": "2018-01-01", "b_end_date_exclusive": "2018-02-01",
    "a_counting_method": "COUNT(DISTINCT order_id)",
    "b_counting_method": "COUNT(DISTINCT order_id)",
}

CASES = {
    "1. all vs delivered (expect verified, status_filter)":
        {**BASE, "a_status": "all", "b_status": "delivered"},
    "2. shipped vs canceled (expect unsupported_comparison)":
        {**BASE, "a_status": "shipped", "b_status": "canceled"},
    "3. data changed (expect needs_context)":
        {**BASE, "a_status": "all", "b_status": "delivered", "same_database_state": False},
}

for name, args in CASES.items():
    print(name)
    result = verify_discrepancy.invoke(args)
    result.pop("references", None)  # long text, hide it
    print(json.dumps(result, indent=2))
    print("-" * 60)

print("retrieve_rules:")
for r in retrieve_rules.invoke({"question": "Why does the status filter change the count?"}):
    print(" -", r["chunk_id"])
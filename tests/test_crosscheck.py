"""Test that the evidence judgement compares the verified tool with an independent basic check."""

from agent.response import evaluate_evidence

INTENT = {
    "kpi": "delivered_order_count",
    "report_a": {"value": 7269, "status": "all", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 7069, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
}
VERIFIED = {
    "tool": "verify_discrepancy", "args": {},
    "result": {"status": "verified", "finding_code": "status_filter",
               "facts": {"report_a_count": 7269, "report_b_count": 7069, "difference": 200},
               "reference_ids": ["kpi_definition.md::section_1", "investigation_rules.md::section_2"]},
}
AGREES = {
    "tool": "check_status_filter",
    "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"},
    "result": {"all_orders": 7269, "filtered_orders": 7069, "difference": 200},
}
DISAGREES = {
    "tool": "check_status_filter",
    "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"},
    "result": {"all_orders": 7269, "filtered_orders": 6900, "difference": 369},
}

CASES = {
    "1. Verified + basic check agrees": ([VERIFIED, AGREES], "sufficient"),
    "2. Verified + basic check disagrees": ([VERIFIED, DISAGREES], "more_checks_needed"),
    "3. Verified alone": ([VERIFIED], "more_checks_needed"),
}

passed = 0
for name, (results, expected) in CASES.items():
    try:
        got = evaluate_evidence(INTENT, "", results)
    except Exception as e:
        print(f"ERROR {name}: {e}")
        continue
    ok = got.evidence_status == expected
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: got {got.evidence_status}, expected {expected}")
    print(f"     why: {got.reasoning}")

print(f"\n{passed} / {len(CASES)} passed")
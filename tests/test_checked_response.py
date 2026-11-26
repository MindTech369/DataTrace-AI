"""Test Step 6 + 7: checked report and code-only fallback."""

import json
from agent.response import write_checked_response, _fallback_report
from agent.validation import validate_report

INTENT = {
    "kpi": "delivered_order_count",
    "report_a": {"value": 7269, "status": "all", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 7069, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
}
TOOL_RESULTS = [{
    "tool": "verify_discrepancy",
    "args": {},
    "result": {
        "status": "verified", "finding_code": "status_filter",
        "facts": {"report_a_count": 7269, "report_b_count": 7069, "difference": 200,
                  "excluded_by_status": {"canceled": 34, "invoiced": 15, "processing": 29,
                                         "shipped": 74, "unavailable": 48}},
        "reference_ids": ["kpi_definition.md::section_1", "investigation_rules.md::section_2"],
    },
}]
EVALUATION = {"evidence_status": "sufficient", "most_likely_cause": "status_filter",
              "rules_used": ["kpi_definition.md::section_1", "investigation_rules.md::section_2"],
              "reasoning": "verify_discrepancy returned verified."}

print("1. Live report with check (expected: source model, valid true)")
out = write_checked_response(INTENT, "", TOOL_RESULTS, EVALUATION)
print("source:", out["source"], "| attempts:", out["attempts"], "| validation:", json.dumps(out["validation"]))
print(out["report"])
print("=" * 70)

print("2. Fallback report (expected: valid true, because code builds it from the evidence)")
fake_validation = {"valid": False, "unknown_numbers": [210], "unknown_references": [], "unknown_dates": []}
fallback = _fallback_report(TOOL_RESULTS, fake_validation)
print(fallback)
print("\nFallback passes the check itself:", validate_report(fallback, INTENT, TOOL_RESULTS)["valid"])
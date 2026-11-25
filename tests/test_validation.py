"""Test Step 7 validation (no model calls)."""

import json
from agent.validation import validate_report

INTENT = {
    "report_a": {"value": 7269, "status": "all", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 7069, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
}
TOOL_RESULTS = [{
    "tool": "verify_discrepancy",
    "result": {
        "status": "verified", "finding_code": "status_filter",
        "facts": {"report_a_count": 7269, "report_b_count": 7069, "difference": 200,
                  "excluded_by_status": {"canceled": 34, "invoiced": 15, "processing": 29,
                                         "shipped": 74, "unavailable": 48}},
        "reference_ids": ["kpi_definition.md::section_1", "investigation_rules.md::section_2"],
    },
}]

REPORTS = {
    "1. Correct report (expected: valid)":
        "## Evidence\n- Report A: 7,269; Report B: 7,069 for January 2018 (2018-01-01 to 2018-02-01).\n"
        "- Difference: 200 (shipped 74, unavailable 48, canceled 34, processing 29, invoiced 15).\n"
        "## Most likely cause\n- Status filter (investigation_rules.md::section_2).",
    "2. Invented number (expected: invalid, 210)":
        "## Evidence\n- Report A: 7,269; Report B: 7,069. Difference: 210.",
    "3. Invented rule and date (expected: invalid, section_9 and 2018-03-01)":
        "## Most likely cause\n- Status filter (investigation_rules.md::section_9), checked until 2018-03-01.",
}

for name, report in REPORTS.items():
    print(name)
    print(json.dumps(validate_report(report, INTENT, TOOL_RESULTS), indent=2))
    print("-" * 60)
    
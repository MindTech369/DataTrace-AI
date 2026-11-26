"""Test Step 7 validation (no model calls). Every case has an automatic assert."""

import json
from agent.validation import validate_report

INTENT = {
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
SUFFICIENT = {"evidence_status": "sufficient", "most_likely_cause": "status_filter"}
INSUFFICIENT = {"evidence_status": "insufficient", "most_likely_cause": None}

GOOD = ("## Evidence\n- Report A: 7,269; Report B: 7,069 for January 2018 (2018-01-01 to 2018-02-01).\n"
        "- The difference is 200 (shipped 74, unavailable 48, canceled 34, processing 29, invoiced 15).\n"
        "## Most likely cause\n- Status filter (investigation_rules.md::section_2).")

# name: (report, evaluation, expected valid, field that must be non-empty)
CASES = {
    "1. Correct report": (GOOD, SUFFICIENT, True, None),
    "2. Invented number 210": (
        "## Evidence\n- Report A: 7,269; Report B: 7,069. Difference: 210.", SUFFICIENT, False, "unknown_numbers"),
    "3. Invented rule and date": (
        "## Most likely cause\n- Status filter (investigation_rules.md::section_9), checked until 2018-03-01.",
        SUFFICIENT, False, "unknown_references"),
    "4. Real number, wrong meaning: difference 7,069": (
        GOOD.replace("The difference is 200", "The difference is 7,069"), SUFFICIENT, False, "wrong_claims"),
    "5. Status counts swapped": (
        GOOD.replace("shipped 74", "shipped 34").replace("canceled 34", "canceled 74"), SUFFICIENT, False, "wrong_claims"),
    "6. Report values swapped": (
        GOOD.replace("Report A: 7,269; Report B: 7,069", "Report A: 7,069; Report B: 7,269"), SUFFICIENT, False, "wrong_claims"),
    "7. Wrong cause": (
        GOOD.replace("- Status filter (", "- Date range (").replace("Status filter", "Date range"),
        SUFFICIENT, False, "wrong_claims"),
    "8. States a cause when evidence is insufficient": (GOOD, INSUFFICIENT, False, "wrong_claims"),
    "9. Insufficient and says so": (
        GOOD.split("## Most likely cause")[0] + "## Most likely cause\n- The cause is not confirmed.",
        INSUFFICIENT, True, None),
}

from pydantic import BaseModel
from typing import Optional


class Evaluation(BaseModel):
    evidence_status: str
    most_likely_cause: Optional[str] = None


CASES["10. Evaluation passed as an object, not a dict"] = (
    GOOD, Evaluation(evidence_status="sufficient", most_likely_cause="status_filter"), True, None)
CASES["11. Empty report and no tool results"] = ("", None, True, None)

# Teaf's review: a duplicate-row count must not pass as the difference,
# and a cause must come from the computed evidence, not from the model.
INTENT_COMBINED = {
    "report_a": {"value": 7269, "status": "all", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 6818, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-01-31"},
}
TOOLS_COMBINED = [
    {"tool": "verify_discrepancy", "args": {}, "result": {"status": "verified", "finding_code": "status_then_date",
     "facts": {"report_a_count": 7269, "report_b_count": 6818, "difference": 451}}},
    {"tool": "check_duplicates", "args": {"table_name": "orders_duplicate_test"},
     "result": {"total_rows": 99466, "unique_orders": 99441, "extra_duplicate_rows": 25}},
]
INTENT_DATE = {
    "report_a": {"value": 7069, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 6818, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-01-31"},
}
TOOLS_DATE_BASIC = [{"tool": "check_date_range", "args": {},
                     "result": {"report_a_count": 7069, "report_b_count": 6818, "difference": 251}}]
TOOLS_COMBINED_PARTS = [
    {"tool": "verify_discrepancy", "args": {}, "result": {"status": "verified", "finding_code": "status_then_date",
     "facts": {"report_a_count": 7269, "report_b_count": 6818, "difference": 451,
               "status_contribution": 200, "date_contribution": 251}}},
    {"tool": "check_status_filter", "args": {"status": "delivered"},
     "result": {"all_orders": 7269, "filtered_orders": 7069, "difference": 200}},
    {"tool": "check_date_range", "args": {},
     "result": {"report_a_count": 7069, "report_b_count": 6818, "difference": 251}},
]
MODEL_SAYS_STATUS = {"evidence_status": "sufficient", "most_likely_cause": "status_filter"}
OTHER = {  # name: (report, intent, tools, evaluation, expected valid)
    "12. Duplicate-row count used as the difference": (
        "## Evidence\n- The difference is 25.\n## Most likely cause\n- Caused by the status filter and the date range.",
        INTENT_COMBINED, TOOLS_COMBINED, {"evidence_status": "sufficient"}, False),
    "13. Correct difference and duplicate-row count": (
        "## Evidence\n- The difference is 451. The table has 25 extra duplicate rows.\n"
        "## Most likely cause\n- Caused by the status filter and the date range.",
        INTENT_COMBINED, TOOLS_COMBINED, {"evidence_status": "sufficient"}, True),
    "14. Model's wrong cause, basic checks only": (
        "## Most likely cause\n- The difference is caused by the status filter.",
        INTENT_DATE, TOOLS_DATE_BASIC, MODEL_SAYS_STATUS, False),
    "15. Cause confirmed by code from the basic checks": (
        "## Most likely cause\n- The difference is caused by the date range.",
        INTENT_DATE, TOOLS_DATE_BASIC, MODEL_SAYS_STATUS, True),
    "16. Report adds a cause the evidence does not confirm": (
        "## Most likely cause\n- The difference is caused by the date range and the status filter.",
        INTENT_DATE, TOOLS_DATE_BASIC, MODEL_SAYS_STATUS, False),
    "17. Insufficient, said in other words": (
        "## Most likely cause\n- There is not enough evidence to determine the cause.",
        INTENT_DATE, TOOLS_DATE_BASIC, {"evidence_status": "insufficient"}, True),
    "18. Combined cause, each part of the difference": (
        "## Evidence\n- The status filter accounts for a difference of 200, and the date range for a difference of 251.\n"
        "## Most likely cause\n- Caused by the status filter and the date range.",
        INTENT_COMBINED,
        [{"tool": "verify_discrepancy", "args": {}, "result": {"status": "verified", "finding_code": "status_then_date",
          "facts": {"report_a_count": 7269, "report_b_count": 6818, "difference": 451,
                    "status_contribution": 200, "date_contribution": 251}}}],
        {"evidence_status": "sufficient"}, True),
    # Teaf's second review
    "19. Combined cause: total difference stated as one part": (
        "## Evidence\n- The difference between the two reports is 200.\n"
        "## Most likely cause\n- Caused by the status filter and the date range.",
        INTENT_COMBINED, TOOLS_COMBINED_PARTS, {"evidence_status": "sufficient"}, False),
    "20. Combined cause: parts swapped": (
        "## Evidence\n- The status filter accounts for a difference of 251, and the date range for a difference of 200.\n"
        "## Most likely cause\n- Caused by the status filter and the date range.",
        INTENT_COMBINED, TOOLS_COMBINED_PARTS, {"evidence_status": "sufficient"}, False),
    "21. Cause from a result that is not verified": (
        "## Most likely cause\n- The difference is caused by the status filter.",
        INTENT, [{"tool": "verify_discrepancy", "args": {},
                  "result": {"status": "conflicting_evidence", "finding_code": "status_filter"}}],
        {"evidence_status": "sufficient"}, False),
    "22. Cause from a failed basic check (error inside the result)": (
        "## Most likely cause\n- The difference is caused by the status filter.",
        INTENT, [{"tool": "check_status_filter", "args": {}, "result": {"error": "database is locked"}}],
        {"evidence_status": "sufficient"}, False),
    "23. Cause from a basic check with an invalid_input status": (
        "## Most likely cause\n- The difference is caused by the status filter.",
        INTENT, [{"tool": "check_status_filter", "args": {}, "result": {"status": "invalid_input"}}],
        {"evidence_status": "sufficient"}, False),
}

passed = 0
for name, (report, evaluation, want_valid, field) in CASES.items():
    tools = [] if name.startswith("11.") else TOOL_RESULTS
    result = validate_report(report, INTENT, tools, evaluation=evaluation)
    ok = result["valid"] == want_valid and (field is None or bool(result[field]))
    passed += ok
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        print(json.dumps(result, indent=2))

for name, (report, intent, tools, evaluation, want_valid) in OTHER.items():
    result = validate_report(report, intent, tools, evaluation=evaluation)
    ok = result["valid"] == want_valid
    passed += ok
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        print(json.dumps(result, indent=2))

total = len(CASES) + len(OTHER)
print(f"\n{passed} / {total} passed")
assert passed == total
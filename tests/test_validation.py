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
passed = 0
for name, (report, evaluation, want_valid, field) in CASES.items():
    tools = [] if name.startswith("11.") else TOOL_RESULTS
    result = validate_report(report, INTENT, tools, evaluation=evaluation)
    ok = result["valid"] == want_valid and (field is None or bool(result[field]))
    passed += ok
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        print(json.dumps(result, indent=2))

print(f"\n{passed} / {len(CASES)} passed")
assert passed == len(CASES)
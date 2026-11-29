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

#  review: a duplicate-row count must not pass as the difference,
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
INTENT_TWO_STATUSES = {
    "report_a": {"value": 74, "status": "shipped", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 34, "status": "canceled", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
}
TOOLS_TWO_STATUSES = [{"tool": "check_status_filter", "args": {"status": "canceled"},
                       "result": {"all_orders": 7269, "filtered_orders": 34, "difference": 7235,
                                  "excluded_by_status": {"delivered": 7069, "shipped": 74, "unavailable": 48,
                                                         "processing": 29, "invoiced": 15}}}]
MODEL_SAYS_STATUS = {"evidence_status": "sufficient", "most_likely_cause": "status_filter"}
TOOLS_DATE_ONLY_IN = [{"tool": "verify_discrepancy", "args": {}, "result": {
    "status": "verified", "finding_code": "date_range",
    "facts": {"difference": 251, "only_in_a": 251, "only_in_b": 0,
              "report_a_count": 7069, "report_b_count": 6818}}}] + TOOLS_DATE_BASIC

# Real tool results from the full evaluation run (cases 5 and 8).
VERIFY_COMBINED = {"tool": "verify_discrepancy", "args": {}, "result": {
    "status": "verified", "finding_code": "status_then_date",
    "facts": {"report_a_count": 7269, "report_b_count": 6818, "difference": 451,
              "status_contribution": 200, "date_contribution": 251}}}
TOOLS_DATE_FIRST = [VERIFY_COMBINED,  # status checked on Report B's period, dates with all statuses
    {"tool": "check_status_filter", "args": {"start_date": "2018-01-01", "end_date": "2018-01-31", "status": "delivered"},
     "result": {"all_orders": 7013, "filtered_orders": 6818, "difference": 195}},
    {"tool": "check_date_range", "args": {"status": "all"},
     "result": {"status": None, "report_a_count": 7269, "report_b_count": 7013, "difference": 256}}]
INTENT_DUP = {
    "report_a": {"value": 7094, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
    "report_b": {"value": 7069, "status": "delivered", "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"},
}
TOOLS_DUP = [
    {"tool": "verify_discrepancy", "args": {}, "result": {"status": "verified", "finding_code": "duplicate_rows",
     "facts": {"report_a_count": 7094, "report_b_count": 7069, "difference": 25, "extra_duplicate_rows": 25}}},
    {"tool": "check_duplicates", "args": {"table_name": "orders_duplicate_test"},
     "result": {"total_rows": 7094, "unique_orders": 7069, "extra_duplicate_rows": 25}}]
CAUSE_BOTH = "\n## Most likely cause\n- Caused by the status filter and the date range."
CAUSE_DUP = "\n## Most likely cause\n- Caused by duplicate rows."
# Review: a matching difference is not enough; both reported values must be reproduced.
JAN = {"start_date": "2018-01-01", "end_date_exclusive": "2018-02-01", "counting_method": "COUNT(DISTINCT order_id)"}
STATUS_CHECK_JAN = {"tool": "check_status_filter",
                    "args": {"status": "delivered", "start_date": "2018-01-01", "end_date": "2018-02-01"},
                    "result": {"all_orders": 7269, "filtered_orders": 7069, "difference": 200,
                               "excluded_by_status": {"shipped": 74, "unavailable": 48, "canceled": 34,
                                                      "processing": 29, "invoiced": 15}}}
CONFLICTING = {"tool": "verify_discrepancy", "args": {},
               "result": {"status": "conflicting_evidence", "reason": "Computed results do not reproduce the supplied report counts."}}
INTENT_WRONG_VALUES = {"report_a": {**JAN, "value": 7469, "status": "all"},
                       "report_b": {**JAN, "value": 7269, "status": "delivered"}}
INTENT_RIGHT_VALUES = {"report_a": {**JAN, "value": 7269, "status": "all"},
                       "report_b": {**JAN, "value": 7069, "status": "delivered"}}
CAUSE_STATUS = "## Evidence\n- The difference is 200.\n## Most likely cause\n- The difference is caused by the status filter."
DATE_CHECK = {"tool": "check_date_range", "args": {},
              "result": {"status": "delivered", "report_a_count": 7069, "report_b_count": 6818, "difference": 251}}
DUP_CHECK = {"tool": "check_duplicates", "args": {"table_name": "orders_duplicate_test"},
             "result": {"total_rows": 7079, "unique_orders": 7069, "extra_duplicate_rows": 10}}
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
    "24. Shipped vs canceled, counts reproduced by the status check": (
        "## Evidence\n- Report A: 74; Report B: 34.\n## Most likely cause\n- The discrepancy is caused by the different status filters.",
        INTENT_TWO_STATUSES, TOOLS_TWO_STATUSES, {"evidence_status": "sufficient"}, True),
    "25. Shipped vs canceled, report counts not reproduced": (
        "## Evidence\n- Report A: 80; Report B: 34.\n## Most likely cause\n- The discrepancy is caused by the different status filters.",
        {**INTENT_TWO_STATUSES, "report_a": {**INTENT_TWO_STATUSES["report_a"], "value": 80}},
        TOOLS_TWO_STATUSES, {"evidence_status": "sufficient"}, False),
    "26. Gap between the two reported values is accepted": (
        "## Evidence\n- Report A: 74; Report B: 34. The difference between the two reports is 40.\n"
        "## Most likely cause\n- The discrepancy is caused by the different status filters.",
        INTENT_TWO_STATUSES, TOOLS_TWO_STATUSES, {"evidence_status": "sufficient"}, True),
    # Evaluation run: "Report B excludes 251" states the change, not Report B's value.
    "27. Report B excludes the difference": (
        "## Evidence\n- Report B excludes 251 orders.\n## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_BASIC, {"evidence_status": "sufficient"}, True),
    "28. Report B excludes a wrong number": (
        "## Evidence\n- Report B excludes 7,069 orders.\n## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_BASIC, {"evidence_status": "sufficient"}, False),
    "29. Report B value is still checked": (
        "## Evidence\n- Report B: 251 orders.\n## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_BASIC, {"evidence_status": "sufficient"}, False),
    # Evaluation run: "only in Report A, and 0 only in Report B" uses only_in_a / only_in_b.
    "30. Orders only in each report": (
        "## Evidence\n- 251 orders appear only in Report A, and 0 orders appear only in Report B.\n"
        "## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_ONLY_IN, {"evidence_status": "sufficient"}, True),
    "31. Orders only in each report, swapped": (
        "## Evidence\n- Only in Report A: 0 orders. Only in Report B: 251 orders.\n"
        "## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_ONLY_IN, {"evidence_status": "sufficient"}, False),
    "32. Report A value 0 is still caught": (
        "## Evidence\n- Report A: 0 orders.\n## Most likely cause\n- Caused by the date range.",
        INTENT_DATE, TOOLS_DATE_ONLY_IN, {"evidence_status": "sufficient"}, False),
    # Full evaluation run: phrasings Gemini used that were wrongly rejected, and the holes found.
    "33. Each part named in its own half of the sentence": (
        "## Evidence\n- There is a difference of 200 orders from the status filter and a difference of 251 orders from the date range."
        + CAUSE_BOTH, INTENT_COMBINED, TOOLS_COMBINED_PARTS, {"evidence_status": "sufficient"}, True),
    "34. Report B differs by the total": (
        "## Evidence\n- Report B differs from Report A by 451 orders." + CAUSE_BOTH,
        INTENT_COMBINED, TOOLS_COMBINED_PARTS, {"evidence_status": "sufficient"}, True),
    "35. Report B differs by one part only": (
        "## Evidence\n- Report B differs by 200 orders." + CAUSE_BOTH,
        INTENT_COMBINED, TOOLS_COMBINED_PARTS, {"evidence_status": "sufficient"}, False),
    "36. Parts from the other order of checks (date first)": (
        "## Evidence\n- A difference of 195 orders comes from the status filter, and a difference of 256 orders from the date range."
        + CAUSE_BOTH, INTENT_COMBINED, TOOLS_DATE_FIRST, {"evidence_status": "sufficient"}, True),
    "37. A count from another period is not Report B's value": (
        "## Evidence\n- Report B: 7,013." + CAUSE_BOTH,
        INTENT_COMBINED, TOOLS_DATE_FIRST, {"evidence_status": "sufficient"}, False),
    "38. A count from another period is not Report A's value": (
        "## Evidence\n- Report A: 7,013." + CAUSE_BOTH,
        INTENT_COMBINED, TOOLS_DATE_FIRST, {"evidence_status": "sufficient"}, False),
    "39. Report A is higher than Report B by the duplicate rows": (
        "## Evidence\n- Report A is higher than Report B by 25 orders." + CAUSE_DUP,
        INTENT_DUP, TOOLS_DUP, {"evidence_status": "sufficient"}, True),
    "40. Report A contains the extra duplicate rows": (
        "## Evidence\n- Report A contains 25 extra duplicate rows." + CAUSE_DUP,
        INTENT_DUP, TOOLS_DUP, {"evidence_status": "sufficient"}, True),
    "41. Report B value 25 is still caught": (
        "## Evidence\n- Report B: 25 orders." + CAUSE_DUP,
        INTENT_DUP, TOOLS_DUP, {"evidence_status": "sufficient"}, False),
    "42. Same difference, but the reported values are not reproduced": (
        CAUSE_STATUS, INTENT_WRONG_VALUES, [STATUS_CHECK_JAN], {"evidence_status": "sufficient"}, False),
    "43. Reported values not reproduced and verify found conflicting evidence": (
        CAUSE_STATUS, INTENT_WRONG_VALUES, [CONFLICTING, STATUS_CHECK_JAN], {"evidence_status": "sufficient"}, False),
    "44. Both reported values reproduced by the status check": (
        CAUSE_STATUS, INTENT_RIGHT_VALUES, [STATUS_CHECK_JAN], {"evidence_status": "sufficient"}, True),
    "45. Date range: same difference, wrong reported values": (
        "## Most likely cause\n- The difference is caused by the date range.",
        {"report_a": {**JAN, "value": 7269, "status": "delivered"},
         "report_b": {**JAN, "value": 7018, "status": "delivered", "end_date_exclusive": "2018-01-31"}},
        [DATE_CHECK], {"evidence_status": "sufficient"}, False),
    "46. Duplicates: extra rows cover the gap, wrong reported values": (
        "## Most likely cause\n- The difference is caused by duplicate rows.",
        {"report_a": {**JAN, "value": 7279, "status": "delivered", "counting_method": "COUNT(*)"},
         "report_b": {**JAN, "value": 7269, "status": "delivered"}},
        [DUP_CHECK], {"evidence_status": "sufficient"}, False),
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
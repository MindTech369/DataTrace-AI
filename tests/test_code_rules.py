"""Test the code rules that check the model's decisions (no model calls). Every case has an assert.

Part A: _crosscheck in response.py — a verified result is sufficient only after a
        successful independent basic check agrees with it.
Part B: _require_settings in intent.py — required settings the model left empty
        are listed in missing_info, so the agent asks instead of guessing.
Part C: plan_investigation in planning.py — with missing info, no tool runs.
"""

from agent.response import _crosscheck, EvidenceEvaluation, evaluate_evidence
from agent.intent import _require_settings, IntentResult, ReportSettings
from agent.planning import plan_investigation

passed = total = 0


def expect(name, got, want):
    global passed, total
    total += 1
    ok = got == want
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: got {got}, expected {want}")


def verified(code, difference):
    return {"tool": "verify_discrepancy", "args": {},
            "result": {"status": "verified", "finding_code": code, "facts": {"difference": difference}}}


def basic(tool, **result):
    return {"tool": tool, "args": {}, "result": result}


FAILED = {"tool": "check_status_filter", "args": {}, "error": "database is locked"}
SUFFICIENT = EvidenceEvaluation(evidence_status="sufficient", reasoning="model said sufficient")

print("Part A: cross-check")
cases = [
    ("basic check agrees", [verified("status_filter", 200), basic("check_status_filter", difference=200)], "sufficient"),
    ("verified tool alone", [verified("status_filter", 200)], "more_checks_needed"),
    ("basic check disagrees", [verified("status_filter", 200), basic("check_status_filter", difference=369)], "more_checks_needed"),
    ("only a failed basic check", [verified("status_filter", 200), FAILED], "more_checks_needed"),
    ("basic check with no comparable number", [verified("status_filter", 200), basic("check_duplicates", total_rows=99441)], "more_checks_needed"),
    ("failed check plus an agreeing check", [verified("status_filter", 200), FAILED, basic("check_status_filter", difference=200)], "sufficient"),
    ("duplicate rows cover the difference", [verified("duplicate_rows", 10), basic("check_duplicates", extra_duplicate_rows=10)], "sufficient"),
    ("no duplicate rows", [verified("duplicate_rows", 10), basic("check_duplicates", extra_duplicate_rows=0)], "more_checks_needed"),
    ("combined cause, both checks", [verified("status_then_date", 451), basic("check_status_filter", difference=200), basic("check_date_range", difference=251)], "sufficient"),
    ("combined cause, one check", [verified("status_then_date", 451), basic("check_status_filter", difference=200)], "more_checks_needed"),
    ("error inside the basic result", [verified("status_filter", 200), basic("check_status_filter", error="locked", difference=200)], "more_checks_needed"),
    ("basic result with a failure status", [verified("status_filter", 200), basic("check_status_filter", status="invalid_input", difference=200)], "more_checks_needed"),
]
for name, results, want in cases:
    expect(name, _crosscheck(results, SUFFICIENT).evidence_status, want)


# Rule: unsupported_comparison with no basic check yet means the investigation is not finished.
UNSUPPORTED = {"tool": "verify_discrepancy", "args": {}, "result": {"status": "unsupported_comparison"}}
INSUFFICIENT = EvidenceEvaluation(evidence_status="insufficient", reasoning="model said insufficient")
STATUS_74_34 = basic("check_status_filter", filtered_orders=74, difference=7195)
more = [
    ("unsupported, no basic check, model says insufficient", [UNSUPPORTED], INSUFFICIENT, "more_checks_needed"),
    ("unsupported, no basic check, model says sufficient", [UNSUPPORTED], SUFFICIENT, "more_checks_needed"),
    ("unsupported, basic check ran, model says insufficient", [UNSUPPORTED, STATUS_74_34], INSUFFICIENT, "insufficient"),
    ("unsupported, only a failed basic check", [UNSUPPORTED, FAILED], INSUFFICIENT, "more_checks_needed"),
    ("conflicting evidence stays as the model judged", [{"tool": "verify_discrepancy", "args": {}, "result": {"status": "conflicting_evidence"}}], INSUFFICIENT, "insufficient"),
]
for name, results, judged, want in more:
    expect(name, _crosscheck(results, judged).evidence_status, want)

print("\nPart B: required settings")
FULL = dict(status="all", start_date="2018-01-01", end_date_exclusive="2018-02-01",
            counting_method="COUNT(DISTINCT order_id)")


def intent(b=None, state=True, missing=None, **extra):
    fields = dict(kpi="delivered_order_count", report_a=ReportSettings(**FULL),
                  report_b=ReportSettings(**{**FULL, **(b or {})}), source_table="orders",
                  same_database_state=state, missing_info=missing or [])
    fields.update(extra)
    return _require_settings(IntentResult(**fields))


expect("everything given", intent().missing_info, [])
expect("database state unknown", intent(state=None).missing_info, ["same_database_state"])
expect("already listed, not repeated", intent(state=None, missing=["same_database_state"]).missing_info, ["same_database_state"])
expect("data changed is reported", len(intent(state=False).missing_info), 1)
expect("report B dates missing", intent(b={"start_date": None, "end_date_exclusive": None}).missing_info,
       ["report_b.start_date", "report_b.end_date_exclusive"])
expect("KPI unknown", intent(kpi=None).missing_info, ["kpi"])
expect("status 'Delivered' becomes 'delivered'", intent(b={"status": "Delivered"}).report_b.status, "delivered")
expect("unsupported status is asked about", len(intent(b={"status": "returned"}).missing_info), 1)
expect("date in another format is asked about", len(intent(b={"start_date": "01/01/2018"}).missing_info), 1)
expect("impossible date is asked about", len(intent(b={"end_date_exclusive": "2018-02-30"}).missing_info), 1)
expect("end before start is asked about", len(intent(b={"start_date": "2018-02-01", "end_date_exclusive": "2018-01-01"}).missing_info), 1)
no_defaults = intent(b={"counting_method": None}, source_table=None)
expect("counting method default", no_defaults.report_b.counting_method, "COUNT(DISTINCT order_id)")
expect("source table default", no_defaults.source_table, "orders")
expect("defaults are written as assumptions", len(no_defaults.assumptions), 2)

print("\nPart C: no tools with missing info")
# The model is never called here: the code rule returns before it.
expect("missing database state: no tools", plan_investigation(intent(state=None).model_dump()), [])
expect("invalid date: no tools", plan_investigation(intent(b={"start_date": "01/01/2018"}).model_dump()), [])

judged = evaluate_evidence(intent(state=None).model_dump(), "", [])
expect("missing info: judged insufficient without the model", judged.evidence_status, "insufficient")
expect("missing info: the reason names what is missing", "same_database_state" in judged.reasoning, True)

print(f"\n{passed} / {total} passed")
assert passed == total
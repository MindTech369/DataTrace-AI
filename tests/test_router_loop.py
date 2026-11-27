"""Test the loop control with code only (no model calls). Every case has an assert.

Part A: the evidence router returns the right route.
Part B: a simulated loop stops at the right attempt, or as soon as no new check is planned.
Part C: a check is never repeated with the same arguments.
"""

from agent.routing import evidence_router, validation_router, missing_info_router
from agent.planning import drop_repeated_checks

passed = total = 0


def expect(name, got, want):
    global passed, total
    total += 1
    ok = got == want
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'} {name}: got {got}, expected {want}")


# ---------- Part A: router decisions ----------
PLAN = [{"name": "check_date_range", "args": {}}]
print("Part A: evidence router")
expect("more checks needed, attempt 1", evidence_router({"evidence_status": "more_checks_needed", "investigation_attempts": 1, "investigation_plan": PLAN}), "more_checks_needed")
expect("more checks needed, attempt 2", evidence_router({"evidence_status": "more_checks_needed", "investigation_attempts": 2, "investigation_plan": PLAN}), "more_checks_needed")
expect("more checks needed, attempt 3", evidence_router({"evidence_status": "more_checks_needed", "investigation_attempts": 3, "investigation_plan": PLAN}), "max_attempts_reached")
expect("more checks needed, but nothing new was planned", evidence_router({"evidence_status": "more_checks_needed", "investigation_attempts": 1, "investigation_plan": []}), "no_more_checks")
expect("sufficient, attempt 1", evidence_router({"evidence_status": "sufficient", "investigation_attempts": 1}), "sufficient")
expect("insufficient, attempt 2", evidence_router({"evidence_status": "insufficient", "investigation_attempts": 2}), "insufficient")
try:
    evidence_router({"evidence_status": "", "investigation_attempts": 1})
    expect("empty status raises an error", "no error", "ValueError")
except ValueError:
    expect("empty status raises an error", "ValueError", "ValueError")
expect("valid input", validation_router({"validation_status": "valid"}), "valid")
expect("invalid input", validation_router({"validation_status": "invalid"}), "invalid")
expect("missing info asks the user", missing_info_router({"missing_info": ["same_database_state"]}), "needs_clarification")
expect("nothing missing goes on", missing_info_router({"missing_info": []}), "ready")


# ---------- Part B: simulated loop ----------
def run_loop(judgements, plans=None):
    """Same order as the graph: plan, run the tools (attempts + 1 only if a tool ran), judge, route."""
    state = {"investigation_attempts": 0}
    for i, status in enumerate(judgements):
        plan = PLAN if plans is None else plans[i]
        state["investigation_plan"] = plan                      # investigation_planning_node
        if plan:
            state["investigation_attempts"] += 1                # tool_execution_node
        state["evidence_status"] = status                       # evidence_verification_node
        route = evidence_router(state)
        if route != "more_checks_needed":
            return state["investigation_attempts"], route
    return state["investigation_attempts"], "still looping"


print("\nPart B: simulated loop")
expect("sufficient on attempt 1", run_loop(["sufficient"]), (1, "sufficient"))
expect("sufficient on attempt 2", run_loop(["more_checks_needed", "sufficient"]), (2, "sufficient"))
expect("insufficient on attempt 3", run_loop(["more_checks_needed", "more_checks_needed", "insufficient"]), (3, "insufficient"))
expect("never enough: stops at 3", run_loop(["more_checks_needed"] * 10), (3, "max_attempts_reached"))
expect("nothing new to check: stops early", run_loop(["more_checks_needed"] * 3, plans=[PLAN, [], PLAN]), (1, "no_more_checks"))


# ---------- Part C: no repeated checks ----------
print("\nPart C: no repeated checks")
previous = [{"tool": "verify_discrepancy", "args": {"a_status": "all", "b_status": "delivered"}},
            {"tool": "check_status_filter", "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"}}]
new_calls = [
    {"name": "check_status_filter", "args": {"status": "delivered", "end_date": "2018-02-01", "start_date": "2018-01-01"}},
    {"name": "check_status_filter", "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "shipped"}},
    {"name": "retrieve_rules", "args": {"question": "status filter"}},
    {"name": "retrieve_rules", "args": {"question": "status filter"}},
]
kept = drop_repeated_checks(new_calls, previous)
expect("same check, same arguments (different order) is dropped", len([c for c in kept if c["args"].get("status") == "delivered"]), 0)
expect("same check, new arguments is kept", len([c for c in kept if c["args"].get("status") == "shipped"]), 1)
expect("a check repeated inside one plan is kept once", len([c for c in kept if c["name"] == "retrieve_rules"]), 1)
expect("first attempt keeps everything", len(drop_repeated_checks(new_calls[:3], [])), 3)

print(f"\n{passed} / {total} passed")
assert passed == total
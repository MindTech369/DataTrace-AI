"""Rules-only baseline: the same 10 cases WITHOUT the agent and without any model.

The baseline is the fixed investigation workflow in rag/rag_answer.py: investigate() runs
one fixed path (calculate, retrieve rules, render the answer) with no planning, no extra
checks and no language model. It needs the report settings already structured; it cannot
read a plain-language request.

The result is compared with the agent's evaluation (tests/evaluation/agent_evaluation_*.json,
the newest one), to show what the agent adds and what it costs.

Run:   python -m tests.baseline_rules_only
Saves: tests/evaluation/baseline_rules_only_<time>.json
"""

from __future__ import annotations

import contextlib
import json
import time
from copy import deepcopy
from datetime import datetime

from rag.rag_answer import investigate, prepare_investigation
from tests.evaluate_agent import EXPECTED_CAUSE, LOOP_CASES, _fixture_connection
from tests.scenarios import NAMES, ROOT, request_for
from tools.investigation import open_read_only

DB = ROOT / "data" / "datatrace.db"


def loop_request(number: int) -> dict:
    """Cases 9 and 10 as structured requests (the baseline cannot read the plain text)."""
    request = request_for(6)  # same month, delivered, unique order IDs, orders table
    request["question"] = LOOP_CASES[number - 9]["state"]["user_problem"]
    if number == 9:
        request["report_a"]["status"] = "shipped"
        request["report_b"]["status"] = "canceled"
        request["reported_counts"] = {"report_a": 74, "report_b": 34}
    else:
        request["report_a"]["counting_method"] = "COUNT(*)"
        request["reported_counts"] = {"report_a": 7079, "report_b": 7069}
    return request


EXPECTED = {**EXPECTED_CAUSE, 9: "status_filter", 10: None}


def judge(number: int, status: str, cause) -> bool:
    if number == 7:
        return status == "needs_context"          # must ask, not guess
    if EXPECTED[number] is None:
        return status != "answered"               # must not state a cause
    return status == "answered" and cause == EXPECTED[number]


def run_case(number: int) -> dict:
    request = deepcopy(request_for(number)) if number <= 8 else loop_request(number)
    conn = _fixture_connection(number) if number in (3, 8) else open_read_only(DB)
    with contextlib.closing(conn):
        start = time.perf_counter()
        out = investigate(conn, deepcopy(request))
        ms = round(1000 * (time.perf_counter() - start), 1)
        cause = (prepare_investigation(conn, deepcopy(request)).as_dict()["evidence"]["finding_code"]
                 if out.get("status") == "answered" else None)
    return {"case": number, "status": out.get("status"), "cause": cause,
            "correct": judge(number, out.get("status"), cause), "ms": ms, "answer": out.get("answer")}


def newest_agent_evaluation():
    files = sorted((ROOT / "tests" / "evaluation").glob("agent_evaluation_*.json"))
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def main():
    names = {**NAMES, 9: "Shipped vs canceled (outside contract)", 10: "Count the data cannot reproduce"}
    rows = [run_case(n) for n in range(1, 11)]
    agent = newest_agent_evaluation()
    per_case = (agent or {}).get("per_case", {})

    print(f"{'#':>2}  {'Case':40} {'Rules-only':32} {'Agent (3 runs)':>14}")
    for r in rows:
        a = per_case.get(str(r["case"]), {}).get("correct", "-")
        print(f"{r['case']:>2}  {names[r['case']]:40} {('PASS' if r['correct'] else 'FAIL') + ' (' + r['status'] + ')':32} {a:>14}")

    correct = sum(r["correct"] for r in rows)
    summary = {
        "rules_only_correct": f"{correct}/10",
        "rules_only_model_calls": 0,
        "rules_only_average_ms": round(sum(r["ms"] for r in rows) / len(rows), 1),
        "rules_only_input": "structured report settings only",
        "agent_correct_runs": (agent or {}).get("metrics", {}).get("overall_accuracy_%"),
        "agent_average_seconds": (agent or {}).get("metrics", {}).get("average_seconds"),
        "agent_input": "plain-language request",
    }
    print("\nSummary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    out_dir = ROOT / "tests" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"baseline_rules_only_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps({"summary": summary, "cases": rows}, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()
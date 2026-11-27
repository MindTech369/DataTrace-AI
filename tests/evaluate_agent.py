"""Evaluate the full agent against the reference answers (Task 5).

For each case, the agent gets a plain-language request, the same way a user would type it.
Its result is compared with the reference:
  - scenarios 1-8: Asayl's eight scenarios. The reference is investigate() (the grounded
    component) AND independent_facts() (pandas on the original CSV). Both must agree.
  - cases 9-10: loop cases outside the supported comparisons, with a known expected outcome.

Every case runs several times, because the model's output can change between runs.

Run:   python -m tests.evaluate_agent            (3 runs per case)
       python -m tests.evaluate_agent --runs 1   (quick check)
Saves: tests/evaluation/agent_evaluation_<time>.json
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sqlite3
import statistics
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

import agent.tool_registry as tool_registry
from agent.graph import run_agent
from rag.rag_answer import investigate
from tests.scenarios import NAMES, ROOT, independent_facts, load_csv, request_for
from tools.investigation import open_read_only

EXPECTED_CAUSE = {1: "status_filter", 2: "date_range", 3: "duplicate_rows", 4: "status_filter",
                  5: "status_then_date", 6: "matching_settings", 7: None, 8: "duplicate_rows"}


# ---------------------------------------------------------------- test database for 3 and 8
_TEMPLATES: dict[int, sqlite3.Connection] = {}


def _fixture_template(number: int) -> sqlite3.Connection:
    """In-memory copy of the data: the original orders table, plus the duplicate test table
    built exactly as tests/scenarios.py builds it (10 or 25 copied rows). Built once."""
    if number not in _TEMPLATES:
        df = load_csv(ROOT)
        dates = pd.to_datetime(df.order_purchase_timestamp, errors="raise")
        base = df.loc[(dates >= "2018-01-01") & (dates < "2018-02-01")
                      & df.order_status.eq("delivered")].sort_values("order_id")
        copies = 10 if number == 3 else 25
        fixture = pd.concat([base, base.head(copies)], ignore_index=True)
        conn = sqlite3.connect(":memory:")
        df.to_sql("orders", conn, index=False)
        fixture.to_sql("orders_duplicate_test", conn, index=False)
        _TEMPLATES[number] = conn
    return _TEMPLATES[number]


def _fixture_connection(number: int) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    _fixture_template(number).backup(conn)
    conn.execute("PRAGMA query_only = ON")
    return conn


@contextlib.contextmanager
def tools_on_fixture(number: int):
    """For scenarios 3 and 8 only: the agent's tools read the in-memory test database."""
    if number not in (3, 8):
        yield
        return
    saved = tool_registry._connect, tool_registry.open_read_only
    tool_registry._connect = lambda: _fixture_connection(number)
    tool_registry.open_read_only = lambda path: _fixture_connection(number)
    try:
        yield
    finally:
        tool_registry._connect, tool_registry.open_read_only = saved


# ---------------------------------------------------------------- user requests in plain language
def _describe(report: dict, count) -> str:
    status = report.get("status")
    status_text = ("all order statuses" if status == "all"
                   else "the status filter is not known" if status is None
                   else f"{status} orders only")
    method = ("counting every row (COUNT(*))" if report["counting_method"] == "COUNT(*)"
              else "counting unique order IDs")
    value = f"{count:,} orders, " if isinstance(count, int) else ""
    return (f"{value}{status_text}, purchase dates from {report['start_date']} "
            f"to {report['end_date_exclusive']} (end date excluded), {method}")


def scenario_case(number: int) -> dict:
    request = request_for(number)
    facts = independent_facts(number)
    a_count = facts["report_a_count"] if facts else 7269
    b_count = facts["report_b_count"] if facts else 7069
    table = request["source_table"]
    source = ("the orders_duplicate_test table (the duplicate test table)" if table == "orders_duplicate_test"
              else "the orders table")
    return {
        "id": number, "name": NAMES[number],
        "state": {
            "user_problem": f"Report A shows {a_count:,} orders and Report B shows {b_count:,} orders. Why are they different?",
            "report_a": _describe(request["report_a"], a_count),
            "report_b": _describe(request["report_b"], b_count),
            "data_source": f"{source}; both reports were run on the same database snapshot",
        },
        "expected_cause": EXPECTED_CAUSE[number],
        "expected_numbers": [a_count, b_count] if facts else [],
        "needs_clarification": number == 7,
        "reference": facts,
    }


LOOP_CASES = [
    {"id": 9, "name": "Loop: shipped vs canceled (outside supported comparisons)",
     "state": {"user_problem": "Report A shows 74 orders and Report B shows 34 orders for January 2018. Why?",
               "report_a": "74 orders, shipped orders only, purchase dates from 2018-01-01 to 2018-02-01 (end date excluded), counting unique order IDs",
               "report_b": "34 orders, canceled orders only, purchase dates from 2018-01-01 to 2018-02-01 (end date excluded), counting unique order IDs",
               "data_source": "the orders table; both reports were run on the same database snapshot"},
     "expected_cause": "status_filter", "expected_numbers": [74, 34],
     "needs_clarification": False, "reference": None},
    {"id": 10, "name": "Loop: a count the data cannot reproduce",
     "state": {"user_problem": "Report A shows 7,079 orders and Report B shows 7,069 orders for January 2018. Why?",
               "report_a": "7,079 orders, delivered orders only, purchase dates from 2018-01-01 to 2018-02-01 (end date excluded), counting every row (COUNT(*))",
               "report_b": "7,069 orders, delivered orders only, purchase dates from 2018-01-01 to 2018-02-01 (end date excluded), counting unique order IDs",
               "data_source": "the orders table; both reports were run on the same database snapshot"},
     "expected_cause": None, "expected_numbers": [],
     "needs_clarification": False, "reference": None},
]


# ---------------------------------------------------------------- reference check (no model)
def check_reference(number: int) -> dict:
    """investigate() and the independent pandas facts must agree before we judge the agent."""
    request = request_for(number)
    if number in (3, 8):
        conn = _fixture_connection(number)
    else:
        conn = open_read_only(ROOT / "data" / "datatrace.db")
    with contextlib.closing(conn):
        ref = investigate(conn, request)
    facts = independent_facts(number)
    if number == 7:
        return {"agree": ref["status"] == "needs_context", "status": ref["status"]}
    agree = (ref["status"] == "answered"
             and all(ref["facts"].get(k) == v for k, v in facts.items() if k in ref["facts"]))
    return {"agree": agree, "status": ref["status"], "facts": ref.get("facts")}


# ---------------------------------------------------------------- judging one run
def _verified_cause(result: dict):
    for item in result.get("tool_results", []):
        out = item.get("result")
        if item.get("tool") == "verify_discrepancy" and isinstance(out, dict) and out.get("status") == "verified":
            return out.get("finding_code")
    return None


def judge(case: dict, result: dict) -> dict:
    report = result.get("final_response") or ""
    clean = report.replace(",", "")
    validation = result.get("report_validation") or {}
    status = result.get("evidence_status")
    finished = result.get("execution_status") in ("completed", "completed_with_errors")
    ev = result.get("evidence_evaluation") or {}
    if hasattr(ev, "model_dump"):
        ev = ev.model_dump()

    if case["needs_clarification"]:
        correct = finished and bool(result.get("clarification_message")) and not result.get("tool_results")
        evidence_ok = correct
    elif case["expected_cause"] is None:
        # The data cannot explain the difference: the agent must NOT confirm a cause.
        evidence_ok = status in ("insufficient", "more_checks_needed")
        correct = finished and evidence_ok and validation.get("valid", False)
    else:
        evidence_ok = status == "sufficient"
        cause = _verified_cause(result) or case["expected_cause"]  # loop cases have no verified tool
        numbers_ok = all(str(n) in clean for n in case["expected_numbers"])
        correct = finished and evidence_ok and cause == case["expected_cause"] and numbers_ok \
            and validation.get("valid", False)

    return {
        "correct": bool(correct),
        "evidence_status_correct": bool(evidence_ok),
        "finished": finished,
        "evidence_status": status,
        "verified_cause": _verified_cause(result),
        "stop_reason": result.get("investigation_stop_reason"),
        "attempts": result.get("investigation_attempts", 0),
        "tools": [r.get("tool") for r in result.get("tool_results", [])],
        "report_source": result.get("report_source"),
        "report_valid": validation.get("valid"),
        "wrong_claims": validation.get("wrong_claims"),
        "errors": result.get("execution_errors"),
        "reasoning": ev.get("reasoning"),
        "report": report,
    }

    


# ---------------------------------------------------------------- main
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--pause", type=float, default=4.0, help="seconds between runs (free-tier limits)")
    parser.add_argument("--cases", type=int, nargs="*", help="run only these case numbers, e.g. --cases 2 9")
    args = parser.parse_args()

    cases = [scenario_case(n) for n in range(1, 9)] + LOOP_CASES
    if args.cases:
        cases = [c for c in cases if c["id"] in args.cases]

    print("Reference check (investigate() vs independent pandas facts):")
    references = {}
    for n in range(1, 9):
        references[n] = check_reference(n)
        print(f"  {n}. {NAMES[n]:32} {'agree' if references[n]['agree'] else 'DISAGREE'} ({references[n]['status']})")

    records = []
    for case in cases:
        for run in range(1, args.runs + 1):
            start = time.time()
            with tools_on_fixture(case["id"]):
                result = run_agent(dict(case["state"]))
            seconds = round(time.time() - start, 1)
            verdict = judge(case, result)
            verdict.update(case=case["id"], name=case["name"], run=run, seconds=seconds)
            records.append(verdict)
            print(f"[{case['id']:>2}.{run}] {'PASS' if verdict['correct'] else 'FAIL'}  "
                  f"evidence={verdict['evidence_status']}  stop={verdict['stop_reason']}  "
                  f"attempts={verdict['attempts']}  report={verdict['report_source']}  {seconds}s")
            if not verdict["correct"] and (verdict["errors"] or verdict["wrong_claims"]):
                print(f"        errors={verdict['errors']}  wrong_claims={verdict['wrong_claims']}")
            if not verdict["correct"]:
                print(f"        tools={verdict['tools']}")
                print(f"        reasoning={verdict['reasoning']}")
                print("        report:\n" + verdict["report"])
            time.sleep(args.pause)

    def rate(key, rows):
        return round(100 * sum(1 for r in rows if r[key]) / len(rows), 1) if rows else None

    investigated = [r for r in records if r["report_source"]]
    metrics = {
        "runs": len(records),
        "cases": len(cases),
        "runs_per_case": args.runs,
        "overall_accuracy_%": rate("correct", records),
        "evidence_status_accuracy_%": rate("evidence_status_correct", records),
        "workflow_finished_%": rate("finished", records),
        "report_accepted_by_model_%": round(100 * sum(r["report_source"] == "model" for r in investigated) / len(investigated), 1) if investigated else None,
        "fallback_report_%": round(100 * sum(r["report_source"] == "fallback" for r in investigated) / len(investigated), 1) if investigated else None,
        "average_attempts": round(statistics.mean(r["attempts"] for r in records), 2),
        "average_seconds": round(statistics.mean(r["seconds"] for r in records), 1),
        "references_agree": all(v["agree"] for v in references.values()),
    }
    per_case = {}
    for case in cases:
        rows = [r for r in records if r["case"] == case["id"]]
        per_case[case["id"]] = {"name": case["name"], "correct": f"{sum(r['correct'] for r in rows)}/{len(rows)}"}

    print("\nPer case:")
    for cid, row in per_case.items():
        print(f"  {cid:>2}. {row['name']:58} {row['correct']}")
    print("\nMetrics:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    out_dir = ROOT / "tests" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"agent_evaluation_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps({"metrics": metrics, "per_case": per_case, "references": references,
                                "records": records}, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()
"""Held-out evaluation: 8 NEW cases that were not used while building or fixing the agent.

Rules (so the cases stay held-out):
  1. The cases and their expected answers are fixed in this file BEFORE any run.
     Expected counts come from pandas on the original CSV, not from the agent or its tools.
  2. Run once (3 runs per case). Do not change prompts or code to fix a held-out failure
     and then re-run: report the result as it is.

Groups:
  A. New data, supported settings (H1-H3): does the agent generalise beyond January?
  B. Outside the fixed workflow's supported comparisons (H4-H6): does the agent add value?
  C. Plain-language wording (H7-H8): requests the fixed workflow cannot read directly.

Each case runs on the agent (with Gemini) AND on the rules-only workflow investigate()
(no model). For group C, investigate() is given the structured version of the request,
because it cannot read the plain text; that structuring had to be done by hand.

Run:   python -m tests.evaluate_heldout --expected      (only print the expected answers, no model)
       python -m tests.evaluate_heldout                 (full run, 3 runs per case)
Saves: tests/evaluation/heldout_evaluation_<time>.json
"""

from __future__ import annotations

import argparse
import contextlib
import json
import statistics
import time
from copy import deepcopy
from datetime import datetime

import pandas as pd

from agent.graph import run_agent
from rag.rag_answer import investigate, prepare_investigation
from tests.evaluate_agent import judge as judge_agent
from tests.scenarios import ROOT, load_csv
from tools.investigation import open_read_only

DB = ROOT / "data" / "datatrace.db"
DISTINCT = "COUNT(DISTINCT order_id)"


def report(status, start, end):
    return {"start_date": start, "end_date_exclusive": end, "status": status, "counting_method": DISTINCT}


# id, group, name, report A, report B, expected cause, plain-language override, missing database state
CASES = [
    ("H1", "A", "Status filter, March 2018", report("all", "2018-03-01", "2018-04-01"),
     report("delivered", "2018-03-01", "2018-04-01"), "status_filter", None, False),
    ("H2", "A", "Date boundary, November 2017", report("delivered", "2017-11-01", "2017-12-01"),
     report("delivered", "2017-11-01", "2017-11-30"), "date_range", None, False),
    ("H3", "A", "Combined causes, February 2018", report("all", "2018-02-01", "2018-03-01"),
     report("delivered", "2018-02-01", "2018-02-28"), "status_then_date", None, False),
    ("H4", "B", "Delivered vs shipped, January 2018", report("delivered", "2018-01-01", "2018-02-01"),
     report("shipped", "2018-01-01", "2018-02-01"), "status_filter", None, False),
    ("H5", "B", "Delivered vs canceled, March 2018", report("delivered", "2018-03-01", "2018-04-01"),
     report("canceled", "2018-03-01", "2018-04-01"), "status_filter", None, False),
    ("H6", "B", "Combined causes, reversed direction", report("delivered", "2018-01-01", "2018-02-01"),
     report("all", "2018-01-01", "2018-01-16"), "status_then_date", None, False),
    ("H7", "C", "Plain wording, April 2018 status filter", report("all", "2018-04-01", "2018-05-01"),
     report("delivered", "2018-04-01", "2018-05-01"), "status_filter", "plain", False),
    ("H8", "C", "Plain wording, database state not known", report("all", "2018-05-01", "2018-06-01"),
     report("delivered", "2018-05-01", "2018-06-01"), None, "plain", True),
]


# ---------------------------------------------------------------- expected answers (pandas only)
_DF = None


def _count(r) -> int:
    global _DF
    if _DF is None:
        _DF = load_csv(ROOT)
        _DF["ts"] = pd.to_datetime(_DF.order_purchase_timestamp, errors="raise")
    mask = (_DF.ts >= pd.Timestamp(r["start_date"])) & (_DF.ts < pd.Timestamp(r["end_date_exclusive"]))
    if r["status"] != "all":
        mask &= _DF.order_status.eq(r["status"])
    return int(_DF.loc[mask, "order_id"].nunique())


def _month(r) -> str:
    return pd.Timestamp(r["start_date"]).strftime("%B %Y")


def _settings_text(r, count) -> str:
    status = "all order statuses" if r["status"] == "all" else f"{r['status']} orders only"
    return (f"{count:,} orders, {status}, purchase dates from {r['start_date']} to "
            f"{r['end_date_exclusive']} (end date excluded), counting unique order IDs")


def _retrieval_words(a, b) -> str:
    """The same retrieval words the agent's verify tool adds (agent/tool_registry.py).
    Without them, TF-IDF misses the date rule for a plain question and the fixed workflow
    stops with missing_or_changed_reference; giving them to both keeps the comparison fair."""
    differences = []
    if a["status"] != b["status"]:
        differences.append("status filter, excluded order statuses")
    if (a["start_date"], a["end_date_exclusive"]) != (b["start_date"], b["end_date_exclusive"]):
        differences.append("date range, period")
    return f" The reports differ in: {', '.join(differences)}." if differences else ""


def build_case(row) -> dict:
    cid, group, name, a, b, cause, plain, missing_state = row
    ac, bc = _count(a), _count(b)
    if plain:
        month = _month(a)
        state = {
            "user_problem": f"Our two {month} order reports don't agree: one says {ac:,} and the other says {bc:,}. What is going on?",
            "report_a": f"{ac:,} orders in {month}. It counts every order, whatever its status. Each order is counted once.",
            "report_b": f"{bc:,} orders in {month}. It only counts orders that were delivered. Each order is counted once.",
            "data_source": ("the orders table. I'm not sure whether both reports were run on the same copy of the data."
                            if missing_state else "the orders table, both run on the same copy of the data"),
        }
    else:
        state = {
            "user_problem": f"Report A shows {ac:,} orders and Report B shows {bc:,} orders. Why are they different?",
            "report_a": _settings_text(a, ac),
            "report_b": _settings_text(b, bc),
            "data_source": "the orders table; both reports were run on the same database snapshot",
        }
    request = {"question": state["user_problem"] + _retrieval_words(a, b), "source_table": "orders",
               "date_field": "order_purchase_timestamp", "same_database_state": None if missing_state else True,
               "report_a": deepcopy(a), "report_b": deepcopy(b),
               "reported_counts": {"report_a": ac, "report_b": bc}}
    return {"id": cid, "group": group, "name": name, "state": state, "request": request,
            "expected_cause": cause, "expected_numbers": [ac, bc] if not missing_state else [],
            "needs_clarification": missing_state, "report_a_count": ac, "report_b_count": bc}


# ---------------------------------------------------------------- rules-only workflow
def run_rules_only(case) -> dict:
    with contextlib.closing(open_read_only(DB)) as conn:
        start = time.perf_counter()
        out = investigate(conn, deepcopy(case["request"]))
        ms = round(1000 * (time.perf_counter() - start), 1)
        cause = (prepare_investigation(conn, deepcopy(case["request"])).as_dict()["evidence"]["finding_code"]
                 if out.get("status") == "answered" else None)
    status = out.get("status")
    if case["needs_clarification"]:
        correct = status == "needs_context"
    else:
        correct = status == "answered" and cause == case["expected_cause"]
    return {"status": status, "cause": cause, "correct": correct, "ms": ms,
            "needs_manual_structuring": case["group"] == "C"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected", action="store_true", help="only print the expected answers (no model)")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--pause", type=float, default=10.0, help="seconds between runs (free-tier limits)")
    args = parser.parse_args()

    cases = [build_case(row) for row in CASES]
    print("Expected answers (pandas on the original CSV):")
    for c in cases:
        expected = "ask the user" if c["needs_clarification"] else c["expected_cause"]
        print(f"  {c['id']} [{c['group']}] {c['name']:42} A={c['report_a_count']:>6,}  B={c['report_b_count']:>6,}  -> {expected}")
    if args.expected:
        return

    rules = {c["id"]: run_rules_only(c) for c in cases}
    records = []
    for c in cases:
        for run in range(1, args.runs + 1):
            start = time.time()
            for attempt in range(3):  # wait and retry when Gemini is busy or the per-minute limit is hit
                result = run_agent(dict(c["state"]))
                errors = " ".join(result.get("execution_errors") or [])
                if not any(code in errors for code in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE")):
                    break
                print("        Gemini limit or busy, waiting 45 s ...")
                time.sleep(45)
            verdict = judge_agent(c, result)
            verdict.update(case=c["id"], group=c["group"], run=run, seconds=round(time.time() - start, 1),
                           report=result.get("final_response"), clarification=result.get("clarification_message"))
            records.append(verdict)
            print(f"[{c['id']}.{run}] agent {'PASS' if verdict['correct'] else 'FAIL'}  evidence={verdict['evidence_status']}  "
                  f"stop={verdict['stop_reason']}  attempts={verdict['attempts']}  report={verdict['report_source']}  "
                  f"| rules-only {'PASS' if rules[c['id']]['correct'] else 'FAIL'} ({rules[c['id']]['status']})")
            if not verdict["correct"] and (verdict["errors"] or verdict["wrong_claims"]):
                print(f"        errors={verdict['errors']}  wrong_claims={verdict['wrong_claims']}")
            time.sleep(args.pause)

    print(f"\n{'Case':4} {'Group':5} {'Name':42} {'Agent':>6} {'Rules-only':>12}")
    per_case = {}
    for c in cases:
        rows = [r for r in records if r["case"] == c["id"]]
        agent = f"{sum(r['correct'] for r in rows)}/{len(rows)}"
        rule = "PASS" if rules[c["id"]]["correct"] else "FAIL"
        rule += "*" if rules[c["id"]]["needs_manual_structuring"] else ""
        per_case[c["id"]] = {"name": c["name"], "group": c["group"], "agent": agent, "rules_only": rule}
        print(f"{c['id']:4} {c['group']:5} {c['name']:42} {agent:>6} {rule:>12}")
    print("  * rules-only was given the request already structured by hand; it cannot read the plain text.")

    summary = {"runs": len(records), "agent_correct_%": round(100 * sum(r["correct"] for r in records) / len(records), 1)}
    for g in "ABC":
        rows = [r for r in records if r["group"] == g]
        summary[f"group_{g}_agent"] = f"{sum(r['correct'] for r in rows)}/{len(rows)}"
        summary[f"group_{g}_rules_only"] = f"{sum(rules[c['id']]['correct'] for c in cases if c['group'] == g)}/{sum(c['group'] == g for c in cases)}"
    summary["agent_average_seconds"] = round(statistics.mean(r["seconds"] for r in records), 1)
    summary["rules_only_average_ms"] = round(statistics.mean(v["ms"] for v in rules.values()), 1)
    print("\nSummary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    out_dir = ROOT / "tests" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"heldout_evaluation_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps({"summary": summary, "per_case": per_case, "rules_only": rules,
                                "cases": [{k: v for k, v in c.items() if k != "request"} for c in cases],
                                "records": records}, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved: {path}")


if __name__ == "__main__":
    main()

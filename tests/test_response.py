"""Test evidence evaluation and report writing."""

import time
from pathlib import Path

from agent.planning import run_checks
from agent.response import evaluate_evidence, write_response
from rag.retrieval import KnowledgeRetriever

KB = Path(__file__).resolve().parent.parent / "rag" / "knowledge_base"
JAN = {"start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"}
STATUS = {"kpi": "delivered_order_count",
          "report_a": {"value": 7269, "status": "all", **JAN},
          "report_b": {"value": 7069, "status": "delivered", **JAN}}
UNKNOWN = {"kpi": "delivered_order_count",
           "report_a": {"value": 7079, "status": "delivered", **JAN},
           "report_b": {"value": 7069, "status": "delivered", **JAN}}
STATUS_CHECK = {"name": "check_status_filter",
                "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"}}
DATE_CHECK = {"name": "check_date_range",
              "args": {"start_a": "2018-01-01", "end_a": "2018-02-01",
                       "start_b": "2018-01-01", "end_b": "2018-02-01", "status": "delivered"}}


def get_rules(question: str) -> str:
    items = KnowledgeRetriever(KB).retrieve(question, top_k=3)
    return "\n\n".join(f"[{i['chunk_id']}]\n{i['text']}" for i in items)


CASES = [
    ("1. Status filter (expected: sufficient)", STATUS, [STATUS_CHECK]),
    ("2. Value that cannot be reproduced (expected: insufficient or more_checks_needed)", UNKNOWN,
     [DATE_CHECK, {"name": "check_duplicates", "args": {"table_name": "orders"}}]),
    ("3. One check fails, one succeeds (expected: sufficient)", STATUS,
     [STATUS_CHECK, {"name": "check_duplicates", "args": {"table_name": "customers"}}]),
]

for name, intent, checks in CASES:
    print("=" * 70 + "\n" + name)
    rules, results = get_rules("January 2018 delivered order counts differ"), run_checks(checks)
    evaluation = evaluate_evidence(intent, rules, results)
    print("Status:", evaluation.evidence_status, "| Cause:", evaluation.most_likely_cause)
    print("Why:   ", evaluation.reasoning)
    print("\n" + write_response(intent, rules, results, evaluation.model_dump()))
    time.sleep(5)

# 4. Stopped at the attempt limit: the judgement stays "more_checks_needed"
print("=" * 70 + "\n4. Max attempts reached (expected: report says it stopped after 3 attempts)")
results = run_checks([DATE_CHECK])
stuck = {"evidence_status": "more_checks_needed", "most_likely_cause": None,
         "rules_used": [], "reasoning": "check_duplicates has not been run yet."}
print(write_response(UNKNOWN, get_rules("delivered order counts differ"), results, stuck,
                     stop_reason="max_attempts_reached"))
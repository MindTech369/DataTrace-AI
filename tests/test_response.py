"""Test Evidence Reasoning + Final Response on two cases."""

from pathlib import Path

from agent.planning import run_checks
from agent.response import write_response
from rag.retrieval import KnowledgeRetriever

KB = Path(__file__).resolve().parent.parent / "rag" / "knowledge_base"
JAN = {"start_date": "2018-01-01", "end_date_exclusive": "2018-02-01"}


def get_rules(question: str) -> str:
    """Retrieve KPI rules with the team's RAG retriever."""
    items = KnowledgeRetriever(KB).retrieve(question, top_k=3)
    return "\n\n".join(f"[{i['chunk_id']}]\n{i['text']}" for i in items)


CASES = [
    {
        "name": "1. Status filter (expected: sufficient)",
        "question": "Why do January 2018 order counts differ between all statuses and delivered?",
        "intent": {
            "kpi": "delivered_order_count",
            "report_a": {"value": 7269, "status": "all", **JAN},
            "report_b": {"value": 7069, "status": "delivered", **JAN},
        },
        "checks": [
            {"name": "check_status_filter",
             "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"}},
        ],
    },
    {
        "name": "2. Value that cannot be reproduced (expected: insufficient)",
        "question": "Why does one January 2018 delivered order report show 7,079 and another 7,069?",
        "intent": {
            "kpi": "delivered_order_count",
            "report_a": {"value": 7079, "status": "delivered", **JAN},
            "report_b": {"value": 7069, "status": "delivered", **JAN},
        },
        "checks": [
            {"name": "check_date_range",
             "args": {"start_a": "2018-01-01", "end_a": "2018-02-01",
                      "start_b": "2018-01-01", "end_b": "2018-02-01", "status": "delivered"}},
            {"name": "check_duplicates", "args": {"table_name": "orders"}},
        ],
    },
        {
        "name": "3. One check fails, one succeeds (expected: sufficient)",
        "question": "Why do January 2018 order counts differ between all statuses and delivered?",
        "intent": {
            "kpi": "delivered_order_count",
            "report_a": {"value": 7269, "status": "all", **JAN},
            "report_b": {"value": 7069, "status": "delivered", **JAN},
        },
        "checks": [
            {"name": "check_status_filter",
             "args": {"start_date": "2018-01-01", "end_date": "2018-02-01", "status": "delivered"}},
            {"name": "check_duplicates", "args": {"table_name": "customers"}},
        ],
    },
]

for case in CASES:
    print("=" * 70)
    print(case["name"])
    result = write_response(
        intent=case["intent"],
        rag_context=get_rules(case["question"]),
        tool_results=run_checks(case["checks"]),
    )
    print("\nStatus:", result.evidence_status)
    print("Cause: ", result.most_likely_cause)
    print("Rules: ", result.rules_used)
    print("\n" + result.final_response)
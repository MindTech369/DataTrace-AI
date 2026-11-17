import argparse
import json
import os
import sqlite3
from getpass import getpass
from pathlib import Path

from tools.data_tools import check_status_filter_sql
from rag.retrieval import KnowledgeRetriever

BASE_DIR = Path(__file__).resolve().parent


def build_payload():
    db_path = BASE_DIR / "data" / "datatrace.db"

    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(
        db_path.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        conn.execute("PRAGMA query_only = ON")
        evidence = check_status_filter_sql(
            conn, "2018-01-01", "2018-02-01"
        )
    finally:
        conn.close()

    retriever = KnowledgeRetriever(BASE_DIR / "rag" / "knowledge_base")
    references = retriever.retrieve(
        "Compare reports with different order status filters.",
        top_k=2
    )

    return {
        "question": (
            "Why do January 2018 order counts differ when report A "
            "includes all statuses and report B includes only delivered?"
        ),
        "report_settings": {
            "source_table": "orders",
            "start_date": "2018-01-01",
            "end_date_exclusive": "2018-02-01",
            "date_field": "order_purchase_timestamp",
            "counting_method": "COUNT(DISTINCT order_id)",
            "report_a_status": "all",
            "report_b_status": "delivered",
            "same_database_state": True,
            "settings_origin": "Known settings of a controlled test case"
        },
        "computed_evidence": evidence,
        "references": [
            {"chunk_id": item["chunk_id"], "text": item["text"]}
            for item in references
        ],
        "known_limitations": [
            "Recorded delivered status does not establish delivery "
            "by the reporting-period end.",
            "The finding applies to the supplied report settings "
            "and the same database state."
        ]
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--generate",
        action="store_true",
        help="Send one paid OpenAI request to generate an explanation."
    )
    args = parser.parse_args()

    payload = build_payload()

    if not args.generate:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        print("\nPreview only. No OpenAI request was sent.")
        return

    from openai import OpenAI
    from rag.rag_answer import generate_answer

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()

    if not api_key:
        api_key = getpass("OpenAI API key: ").strip()

    if not api_key:
        raise ValueError("An API key is required.")

    with OpenAI(
        api_key=api_key,
        max_retries=0,
        timeout=30.0
    ) as client:
        result = generate_answer(
            client, payload, model="gpt-4.1-mini"
        )

    print(result["answer"])
    print("\nInput tokens:", result["input_tokens"])
    print("Output tokens:", result["output_tokens"])


if __name__ == "__main__":
    main()

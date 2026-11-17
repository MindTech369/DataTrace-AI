from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).resolve().parent


def main():
    required_files = [
        "data/datatrace.db",
        "tools/data_tools.py",
        "rag/retrieval.py",
        "rag/rag_answer.py",
        "rag/knowledge_base/kpi_definition.md",
        "rag/knowledge_base/investigation_rules.md",
        "rag/knowledge_base/data_dictionary.md"
    ]

    missing = [
        name for name in required_files
        if not (BASE_DIR / name).is_file()
    ]

    if missing:
        raise FileNotFoundError(f"Missing project files: {missing}")

    from tools import data_tools
    from rag.retrieval import KnowledgeRetriever

    # Check that the generation module can be imported.
    # Importing it must not send an API request.
    from rag.rag_answer import generate_answer

    if not callable(generate_answer):
        raise TypeError("generate_answer is not callable.")

    db_path = BASE_DIR / "data" / "datatrace.db"
    conn = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)

    try:
        conn.execute("PRAGMA query_only = ON")

        result = data_tools.check_status_filter_sql(
            conn, "2018-01-01", "2018-02-01"
        )

        if (result["all_orders"], result["filtered_orders"], result["difference"]) != (7269, 7069, 200):
            raise ValueError(
                "January status-filter result differs from the baseline."
            )

        print("PASS: Database connection and baseline calculation")
    finally:
        conn.close()

    retriever = KnowledgeRetriever(BASE_DIR / "rag" / "knowledge_base")

    results = retriever.retrieve(
        "How should duplicate order IDs affect the KPI?",
        top_k=2
    )

    if not any(
        "RULE-03: Duplicate Orders" in item["text"]
        for item in results
        if item["retrieval_method"] == "tfidf"
    ):
        raise ValueError("Duplicate rule was not retrieved.")

    print("PASS: Knowledge loading and retrieval")
    print("PASS: RAG module import")
    print("Setup check completed. No OpenAI request was sent.")


if __name__ == "__main__":
    main()

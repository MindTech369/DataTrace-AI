# Integration contract

The agent belongs to the agent teammate. This component does not select tools,
plan investigations, interpret arbitrary natural language into SQL, or implement
the interface. The caller supplies explicit, verified report settings.

## Offline entry point

From the repository root (where `rag`, `tools`, and `data` are siblings):

```python
from pathlib import Path
from tools.investigation import open_read_only
from rag.rag_answer import investigate

request = {
    "question": "Why do all-status and delivered January counts differ? RULE-01 Status Filter.",
    "source_table": "orders",
    "date_field": "order_purchase_timestamp",
    "same_database_state": True,
    "report_a": {
        "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01",
        "status": "all", "counting_method": "COUNT(DISTINCT order_id)"
    },
    "report_b": {
        "start_date": "2018-01-01", "end_date_exclusive": "2018-02-01",
        "status": "delivered", "counting_method": "COUNT(DISTINCT order_id)"
    },
    "reported_counts": {"report_a": 7269, "report_b": 7069}
}
with open_read_only(Path("data/datatrace.db")) as connection:
    result = investigate(connection, request)
print(result["status"])
print(result["answer"])
```

`reported_counts` is optional. If supplied, both counts must match the fresh
calculation. Never put `same_database_state=True` unless that assumption is
justified for the comparison. `all` means no status filter; missing/null/unknown
does not mean all. Dates are inclusive start and exclusive end.

Possible result statuses:

| Status | Caller behavior |
|---|---|
| `answered` | Display answer with references and provenance. |
| `needs_context` | Request the named missing setting; do not guess it. |
| `conflicting_evidence` | Investigate source/settings/count mismatch. |
| `unsupported_comparison` | Route to a supported tool/workflow or human. |
| `missing_or_changed_reference` | Review knowledge coverage/version; do not generate. |

Malformed dates and other invalid values can raise `ValueError`; database access
can raise SQLite/OSError exceptions. The backend should display a bounded error,
not claim a cause or success. This is not complete arbitrary-input schema validation.

## Supported comparisons

- Identical report settings, with counts and ID sets directly compared.
- Same dates, all statuses in A versus delivered in B, both distinct counting.
- Same status, differing dates, both distinct counting (including negative difference).
- Same dates/status, A counts rows and B counts distinct IDs.
- Combined: A all-status/full period; B delivered/shorter end date; common start,
  both distinct counting. Contributions are ordered: status first, date second.

Only `orders` and `orders_duplicate_test` are allowlisted. Conflicting status or
purchase timestamps for repeated IDs are rejected, not explained speculatively.
The source is read once into a consistent SQLite SELECT result. No writes occur.

## Optional model path

```python
from rag.rag_answer import prepare_investigation, generate_answer

with open_read_only("data/datatrace.db") as connection:
    prepared = prepare_investigation(connection, request)
# client must already be initialized by the caller; keep its SDK retries disabled.
result = generate_answer(client, prepared, model="gpt-4.1-mini", max_repairs=0)
```

`generate_answer` now requires a `PreparedInvestigation`, not the old
`payload={report_settings, computed_evidence, references}` dictionary. Update old
callers; do not pass arbitrary cached evidence as if freshly verified. Only
`prepare_investigation` should construct the prepared object in application code.
This in-process object is not a security/authentication boundary for hostile code.

The model may only return `finding_code`, typed `facts`, and exact `reference_ids`.
Wrong values, booleans instead of integers, duplicate keys, unknown citations,
extra fields and free prose are rejected. Up to one optional repair is available;
the CLI uses zero. This is not automatic citation editing of an answer.
`ModelContractError.rag_attempts` retains raw rejected output and validation reasons.
API authentication/transport errors are propagated to the caller, not converted
into success. No original model prose is displayed to the end user.

## Knowledge maintenance

The original retriever uses TF-IDF and includes the KPI definition. Required rule
coverage is checked for the selected comparison. A question can fail retrieval;
this is deliberately reported instead of silently inventing a citation.

`rag/knowledge_manifest.json` pins normalized file contents so ordinal chunk IDs
cannot silently point at a different rule. If a knowledge file changes, review
rule meanings, `REQUIRED`, `RULE_SENTENCES`, retrieval results and tests, then
update the manifest deliberately. Merely recomputing hashes is not a semantic review.

## Repository migration

Copy `rag/`, `tools/`, `data/`, the new tests and runners into the appropriate team
branch. Preserve other contributors' files (including injection tests and agent
code). Merge component README content and dependencies rather than replacing the
team's root README or requirements. Historical standalone notebooks remain in the
original backup and are not the supported integration entry point.

Run offline checks from a clean extracted copy, then let another team member run
those same commands. Only the integration owner can verify full agent/interface
behavior. This package does not mark that work complete.

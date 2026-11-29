# DataTrace AI — Backend API Contract

**Version:** 1.2.2 | **Scope:** Backend & Integration | **Date:** 28 November 2026

## Local setup

From the repository root, with the Python virtual environment activated:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-model.txt
python -m pip install fastapi uvicorn httpx
python -m uvicorn backend.main:app --reload
```

Set `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in the root `.env` for live investigations. Never commit `.env` or credentials. The database is `data/datatrace.db`; the offline route does not need a model key. Base URL: `http://127.0.0.1:8000`. Swagger: `/docs`; OpenAPI: `/openapi.json`.

CORS permits HTTP localhost and 127.0.0.1 on ports 3000 and 5173, GET/POST and Content-Type. This is a local development API, not an authenticated production service.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Service and documentation links |
| GET | `/health` | Database readability, key configuration, process-local successful investigation flag |
| POST | `/api/investigate` | Live LangGraph/Gemini investigation |
| POST | `/api/evidence` | Offline read-only SQLite/RAG evidence investigation |

### GET /health

```json
{"status":"ok","database":"read_only_available","gemini_key_configured":true,"agent_live_verified":false}
```

The key flag checks presence, not validity. `agent_live_verified` becomes true after an answered, completed request in the current process; it resets on restart and is not a continuous provider health check. A TestClient process does not update another running Uvicorn process. Database failure returns HTTP 503.

### POST /api/investigate

All four fields are required nonempty strings; extra fields are rejected. The first three allow up to 4,000 characters each; `data_source` up to 1,000.

```json
{
  "user_problem": "Investigate the order count discrepancy. Run verify_discrepancy and independently cross-check its counts using check_status_filter before evaluating evidence.",
  "report_a": "7269 orders, all statuses, 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id)",
  "report_b": "7069 delivered orders, 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id)",
  "data_source": "Same SQLite database snapshot, orders table, order_purchase_timestamp"
}
```

This is the successful diagnostic example; explicit tool guidance is not a required API field or a guarantee of model behavior.

#### Response fields

| Field | Type / meaning |
|---|---|
| `mode` | `agent` |
| `status` | Application outcome (see below) |
| `answer` | User-facing report or safe explanation |
| `execution_status` | `completed`, `completed_with_errors`, `failed` |
| `execution_errors` | Array of sanitized error messages |
| `evidence_status` | String or null; typically `sufficient`, `insufficient`, `more_checks_needed` |
| `missing_info`, `validation_errors` | Arrays of strings |
| `report_validation` | Object with boolean `valid`, or null |
| `report_source` | String or null; typically `model` or `fallback` |
| `rules_used`, `selected_tools` | Arrays of strings; selected tools may represent the latest plan rather than all executed tools |
| `investigation_attempts` | Integer |
| `investigation_stop_reason` | String or null |
| `most_likely_cause` | Computed finding code or null |
| `tool_results` | Array of entries with `tool`, `args`, `result`; results are filtered for public display |

| status | Frontend behavior |
|---|---|
| `answered` | Display accepted report and computed cause; show any execution warnings |
| `failed` | Show failure and sanitized errors; do not present a cause |
| `needs_context` | Request missing/invalid settings; do not present a cause |
| `more_checks_needed` | Show incomplete investigation and available evidence without confirming a cause |
| `insufficient_evidence` | Show evidence limitation without confirming a cause |
| `report_not_verified` | Show computed results only, not rejected model prose; cause is null |

Allowed cause codes: `status_filter`, `date_range`, `duplicate_rows`, `status_then_date`, `matching_settings`. The backend requires a validated model report, sufficient evidence, and a consistent computed cause. When verified primary results exist, their finding codes and facts must agree. Otherwise, the backend reuses the existing internal `agent.validation._basic_findings` function with `report_settings` and original tool results; exactly one allowed finding is required. An unsupported primary comparison does not by itself block a validated basic-check report. In v1.2.2, an unresolved `conflicting_evidence` result from `verify_discrepancy` blocks `answered` even when the model report is valid and evidence is marked sufficient. In that case the API returns `report_not_verified`, a safe explanation, available computed results, and a null cause. Existing failed, clarification and insufficient-evidence outcomes retain precedence. `report_validation.valid` may still be true because it describes the upstream report validation, not backend acceptance.

A conflict can be cleared only by a later successful primary verification for the identical comparison (source table, same snapshot flag, both date ranges, status filters, counting methods and original reported counts). Its integer counts and signed difference must match the original reported values. Missing comparison identity, failed retries, changed settings/counts, or a later unresolved conflict fail closed. Basic checks cannot clear an open conflict. This conservative policy is a backend response guard, not a change to the agent's validation or planning. This internal dependency must be kept compatible with the agent module. `report_validation.valid` alone is not sufficient. A partial execution may still have `status: answered` if evidence and report meet acceptance conditions. Do not infer cause from model text or `selected_tools`.

HTTP 200 can represent any application outcome, including `failed`. Missing model key returns 503; invalid request schema returns 422. Always check HTTP status before interpreting application status. Do not assume `report_validation` is non-null. Use `execution_errors`, not `has_execution_errors`.

### POST /api/evidence

No Gemini call. Required field: `question` (nonempty string, max 4,000). The other fields are schema-optional to permit clarification; complete comparisons require the relevant settings. `source_table` accepts only `orders` or null. `date_field` accepts only `order_purchase_timestamp` or null. `same_database_state` must be a genuine boolean when supplied. Each report accepts `start_date`, `end_date_exclusive`, `status`, and `counting_method` (`COUNT(*)` or `COUNT(DISTINCT order_id)`). Optional `reported_counts` requires both nonnegative integer counts. Extra keys are rejected.

```json
{
  "question": "Explain the difference between the reports",
  "source_table": "orders",
  "date_field": "order_purchase_timestamp",
  "same_database_state": true,
  "report_a": {"start_date":"2018-01-01","end_date_exclusive":"2018-02-01","status":"all","counting_method":"COUNT(DISTINCT order_id)"},
  "report_b": {"start_date":"2018-01-01","end_date_exclusive":"2018-02-01","status":"delivered","counting_method":"COUNT(DISTINCT order_id)"},
  "reported_counts": {"report_a":7269,"report_b":7069}
}
```

Response includes `mode: offline_evidence`, `status`, `answer`, `model_tested: false`. Successful responses also contain `answer_source`, `model_contract_validated`, `version`, `facts`, `cited_references`, `references`, `citation_ids_valid`. Do not assume these additional fields exist on non-answered responses. Statuses: `answered`, `needs_context`, `conflicting_evidence`, `unsupported_comparison`, `missing_or_changed_reference`. HTTP errors: 422 invalid schema/settings, 503 unavailable evidence data, 500 unexpected evidence investigation error.

## Integration constraints

- Delivered Order Count is a project-defined KPI: distinct order IDs, recorded delivered status, purchase timestamp, inclusive start/exclusive end. It does not establish delivery by period end.
- Status/date comparisons require distinct counting under the supported verification contract. Duplicate comparisons use row count versus distinct count under otherwise matching settings; synthetic fixtures are not evidence of original database duplication.
- The backend does not rerun the graph or override its evidence decision. For verified primary results the agent requires an independent basic cross-check; it also supports a separate basic-check path and bounded investigation attempts. Live model behavior can vary.
- No automatic correction or arbitrary SQL endpoint. Tool results are allowlisted and common identifier/error fields are excluded; this is not a comprehensive security audit. Free-text report and reference fields remain part of the response.
- Frontend integration and deployment have not been certified by backend tests. Use the Swagger schema for the current implementation and coordinate contract adoption with the frontend owner.

## Basic-check example (live on v1.2.1; simulated regression on v1.2.2)

Use the same source and January period as above, but set `report_a` to `74 shipped orders, 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id)` and `report_b` to `34 canceled orders, 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id)`. In the successful live test the question explicitly requested `check_status_filter` to reproduce both values. The primary tool returned `unsupported_comparison`; the basic tool returned shipped 74 and canceled 34 in its breakdown. The report was validated and accepted with `status: answered` and `most_likely_cause: status_filter`. The requested difference is 40; the basic tool's own `difference: 7195` compares all orders to shipped orders, not shipped to canceled. Do not display this tool-specific difference as the requested discrepancy.

## Conflict regression (v1.2.2)

For reported counts 7469 and 7269 versus computed counts 7269 and 7069, both differences are 200. When primary verification returns `conflicting_evidence`, an upstream sufficient/valid model report must not produce `answered`. The backend guard returns `report_not_verified` with null cause in the simulated case. The existing `_basic_findings` helper is still inherited: stricter reproduction of both report counts and matching settings in basic-only cases without a primary conflict remains the Agent owner's responsibility. Combined integration after the Agent update and live v1.2.2 verification are pending.

Run the persistent backend conflict suite from the root:

```powershell
python -m unittest discover -s tests -p "test_backend_conflicts.py" -v
```

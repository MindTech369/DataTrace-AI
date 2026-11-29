# Frontend integration handoff

> **Update:** the backend is now implemented in `backend/main.py` (contract: `backend/BACKEND_API (2).md`). Its `/api/investigate` returns a sanitized envelope (`mode: "agent"`, `status`, `answer`, ...), not a raw AgentState, and errors use FastAPI's `detail` format. The frontend supports both; see `frontend/README.md` for the mapping. The sections below describe the original handoff proposal and the AgentState fallback path.

The four inputs and agent output fields below come from the current team code in `agent/state.py`, `agent/graph.py`, and `agent/nodes.py`. The HTTP endpoint and event envelope describe what this frontend expects the integration team to implement.

## Request

`POST /api/investigate` with `Content-Type: application/json`.

```json
{
  "user_problem": "Why do the January order counts differ? KPI: delivered_order_count.",
  "report_a": "7269 orders, all statuses, purchase date from 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id).",
  "report_b": "7069 orders, delivered only, purchase date from 2018-01-01 inclusive to 2018-02-01 exclusive, COUNT(DISTINCT order_id).",
  "data_source": "orders table. Both reports use the same unchanged database snapshot."
}
```

All four fields are required non-empty strings. The frontend rejects blanks and whitespace before submission. The backend must validate types and trim whitespace as well. It should return HTTP 422 with a field map for invalid inputs:

```json
{"error":"validation","fields":{"data_source":"A non-empty string is required."}}
```

A non-empty field can still lack information. The actual agent returns `missing_info` and `clarification_message`, then ends that run. The user edits the preserved four fields and resubmits. The current graph has no resumable checkpoint or conversation token.

## Final response

The frontend supports a plain JSON AgentState object or an object with `state` containing that object. For example:

```json
{
  "execution_status": "completed",
  "validation_status": "valid",
  "identified_kpi": "delivered_order_count",
  "report_settings": {
    "report_a": {"value": 7269},
    "report_b": {"value": 7069}
  },
  "tool_results": [],
  "evidence_status": "insufficient",
  "most_likely_cause": null,
  "rules_used": [],
  "rag_context": "",
  "investigation_attempts": 0,
  "investigation_stop_reason": "insufficient",
  "final_response": "The available evidence does not establish a cause.",
  "report_source": "model",
  "report_validation": {"valid": true},
  "clarification_message": null,
  "missing_info": []
}
```

These are the real output names, rather than the former proposed demo names. All output fields can be missing/null in the UI. It displays empty states without asserting a confirmed cause.

| Agent field | Frontend behavior |
| --- | --- |
| `final_response` | Plain-text final report with original formatting retained. |
| `tool_results` | Checks and their arguments/results. Successful numeric results become evidence tiles. Failed or rejected results remain inconclusive checks. |
| `report_settings.report_a.value`, `report_settings.report_b.value` | Numeric comparison when available. |
| `rag_context`, check result `references` | Actual rules and chunk references, without invented documents or queries. |
| `evidence_status` | Displays `sufficient`, `insufficient`, or `more_checks_needed`. A fallback report does not get a confirmed cause badge. |
| `most_likely_cause` | Shown as supported only when evidence_status is sufficient and report_source is not fallback. |
| `report_source` | Distinct warning when `fallback`. |
| `report_validation` | Expandable code validation result. |
| `clarification_message`, `missing_info` | Request for details with instructions to update retained input. |
| `investigation_attempts`, `investigation_stop_reason` | Actual count and reason returned by the agent. |
| `execution_status` | A failed workflow displays failure and retry. |

Do not send internal model reasoning or credentials. The UI uses the user-facing fields only. The final JSON download contains the supplied user-facing response.

## Optional confirmed progress stream

When progress is implemented by the integration team, use `Content-Type: application/x-ndjson`. Emit one JSON object per line after the actual graph node completes, preserving chronological order:

```json
{"type":"step","sequence":1,"id":"scope","node":"input_validation","status":"done","attempt":0,"max_attempts":3}
{"type":"step","sequence":2,"id":"understand","node":"problem_analysis","status":"done","attempt":0,"max_attempts":3}
{"type":"result","state":{"execution_status":"completed","clarification_message":"Please provide Report B status filter.","missing_info":["report_b.status"],"investigation_attempts":0}}
```

| UI event ID | Actual node |
| --- | --- |
| scope | input_validation |
| understand | problem_analysis |
| retrieve | rag_retrieval |
| plan | investigation_planning |
| checks | tool_execution |
| verify | evidence_verification |
| report | final_response |
| clarify | request_clarification |
| complete | workflow_completion |

The normal graph follows scope → understanding → retrieval → planning → checks → evidence judgement → report writing and code validation → completion. Validation or understanding may branch to clarification. Evidence judgement can loop to planning. Send repeated confirmed events for repeated stages.

The existing router sets MAX_ATTEMPTS to 3. The actual tool node increments investigation_attempts only when a non-empty set of calls runs. Send that count as `attempt`, and the router limit as `max_attempts`. SDK retries and report-writing repairs are separate from investigation attempts.

For plain JSON responses, the frontend displays the final count and leaves stage progress unavailable. Live mode never simulates events. Demo mode alone simulates latency.

## Configuration and errors

`frontend/config.json` supplies `api_base_url` and `timeout_ms`. Run `python frontend/configure.py` with `DATATRACE_API_BASE_URL` and `DATATRACE_REQUEST_TIMEOUT_MS` to generate it, or supply the same public JSON through deployment configuration. Empty base URL means same-origin. The integration team owns endpoint implementation, server validation, CORS and model-key handling.

The UI handles non-2xx responses, connection failure, request deadline, invalid JSON, unexpected content types and interrupted streams. It retains inputs and offers retry. Suggested error identifiers include `busy` for HTTP 409 and `dependencies_unavailable` for HTTP 503. There is no automatic demo fallback.

## Demo evaluation

The explicit Demo switch uses the five fictional cases in `sample-findings.json` and their editable expected answer keys. The evaluation table is labelled and enabled for these fixtures. End-to-end live evaluation belongs to the integration team after they implement the endpoint.

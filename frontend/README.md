# DataTrace AI frontend

## Run and review

From the repository root:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory frontend
```

Open [DataTrace AI](http://127.0.0.1:8000/). Enable the clearly labelled **Demo** checkbox to review the five prepared fictional cases, all result sections, and the evaluation table. The static server serves the frontend. Live calls require the integration team's API.

Live mode collects four required strings matching the current AgentState: `user_problem`, `report_a`, `report_b`, and `data_source`. Each has field-level validation. Describe accurate report filters, dates, counts if known, and the source. When the agent asks for details, edit the retained fields and resubmit. The team graph starts a new workflow for the revised input.

## Handoff to the integration team

The [API contract](./API_CONTRACT.md) documents the actual agent input/output fields and the HTTP interface expected by this UI. `agentAdapter.js` maps AgentState into presentation components. The UI accepts either a plain JSON AgentState response or confirmed NDJSON workflow events followed by a final state.

Set the public backend URL when the API is available:

```powershell
$env:DATATRACE_API_BASE_URL = 'http://127.0.0.1:8001'
$env:DATATRACE_REQUEST_TIMEOUT_MS = '300000'
python frontend/configure.py
```

This generates public `frontend/config.json`. Leave the URL empty for a same-origin API. A deployment can instead supply this JSON through its runtime configuration system. Keep model keys exclusively on the backend. The integration team configures CORS when origins differ.

Live mode never falls back to prepared data on an error. A request deadline or failed connection preserves inputs and offers retry. Demo and Live retain separate form drafts within the page.

## Frontend code and checks

- `api.js` owns data access, response parsing, timeout, and explicit mode switching.
- `mockApi.js` owns the prepared demo path and its simulated latency.
- `agentAdapter.js` maps real AgentState fields to the result view.
- `results.js` handles required fields, modes, language, and workflow history.
- `resultView.js` renders the report, clarification, checks, evidence, references, limitations and fallback label using text nodes.
- `evaluation.js` manages the demo answer key comparison and CSV export.

```powershell
node tests/test_frontend_api.mjs
```

The transport tests use explicit fixtures for responses and failures. They cover stream parsing, mapping, clarification, fallback, failed-check evidence exclusion, timeout, unexpected responses, HTTP validation errors, and all five demo cases. No frontend package dependencies or build step are required.

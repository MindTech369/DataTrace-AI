# DataTrace AI frontend

## Run with the real backend

The UI calls the FastAPI backend in `backend/main.py` (see `backend/BACKEND_API (2).md`). Use two terminals from the repository root.

Terminal 1, backend (port 8000):

```powershell
python -m pip install -r requirements.txt
python -m pip install fastapi uvicorn httpx
python -m uvicorn backend.main:app --reload
```

Live investigations need `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in the root `.env`. Without it `/health` still works and `/api/investigate` returns HTTP 503, which the UI shows as an error.

Terminal 2, frontend (port 5173, one of the origins the backend allows via CORS):

```powershell
python -m http.server 5173 --bind 127.0.0.1 --directory frontend
```

Open http://127.0.0.1:5173/. Do not serve the frontend on port 8000; the backend uses it, and the backend CORS list only allows ports 3000 and 5173.

In Live mode the pipeline panel shows the result of `GET /health` (connected, no Gemini key, or unreachable). `POST /api/investigate` sends the four required strings `user_problem`, `report_a`, `report_b` and `data_source`. `agentAdapter.js` maps the backend envelope (`mode: "agent"`, `status`, `answer`, `tool_results`, ...) to the result view:

| Backend `status` | UI |
| --- | --- |
| `answered` | Supported badge with `most_likely_cause` |
| `report_not_verified`, `insufficient_evidence`, `more_checks_needed` | Insufficient evidence; computed results only, no cause |
| `needs_context` | Request for more information; edit the fields and run again |
| `failed` | Failure, sanitized `execution_errors`, Retry |

A cause is shown only when the status is `answered`. HTTP 422 marks the rejected fields. HTTP 503 shows the server message. A failed connection shows the start command. Live mode never falls back to prepared data.

## Configuration and demo mode

`frontend/config.json` holds `api_base_url` (default `http://127.0.0.1:8000`; `""` means same origin), `timeout_ms` and `demo_mode`. Regenerate it with:

```powershell
$env:DATATRACE_API_BASE_URL = 'http://127.0.0.1:8000'
$env:DATATRACE_REQUEST_TIMEOUT_MS = '300000'
$env:DATATRACE_DEMO_MODE = 'false'
python frontend/configure.py
```

The **Demo** checkbox (or `demo_mode: true`) switches to `mockApi.js` and the five prepared fictional cases. Use it to review the UI and the evaluation table without a backend. Keep model keys on the backend only.

## Frontend code and checks

- `api.js` owns data access, the `/health` check, FastAPI error mapping, timeout, and explicit mode switching.
- `mockApi.js` owns the prepared demo path and its simulated latency.
- `agentAdapter.js` maps the backend `/api/investigate` envelope (and a raw AgentState) to the result view.
- `results.js` handles required fields, modes, language, and workflow history.
- `resultView.js` renders the report, clarification, checks, evidence, references, limitations and fallback label using text nodes.
- `evaluation.js` manages the demo answer key comparison and CSV export.

```powershell
node tests/test_frontend_api.mjs
```

The transport tests use explicit fixtures for responses and failures. They cover the backend envelope statuses, FastAPI 422/503 errors, unreachable backend, the health check, stream parsing, mapping, clarification, fallback, failed-check evidence exclusion, timeout, unexpected responses, HTTP validation errors, and all five demo cases. No frontend package dependencies or build step are required.

# DataTrace AI investigation API contract

The standalone frontend defaults to `USE_MOCK = true` in `api.js`. When the team implements this contract, set that flag to `false` and serve the frontend and endpoint on the same origin. The browser only calls the endpoint below. The mock and the frontend do not depend on the backend's internal orchestration, retrieval, or database.

## Request

`POST /api/investigate` with `Content-Type: application/json`. Send any non-empty subset of these fields. The frontend omits blank values. Report values are finite JSON numbers in the same unit. Use the problem alone for a free-text submission.

```json
{
  "problem": "Why does the September dashboard count more orders than the September export?",
  "kpi": "Orders",
  "report_a": 1240,
  "report_b": 1198,
  "date_range": "September 2018",
  "filters": "Dashboard and month-end export"
}
```

All fields except the two report values are strings. Treat the problem, date range and filters as user-provided descriptions.

## Response

Return a JSON object with HTTP 200 for all investigation outcomes, including insufficient evidence and out-of-scope inputs. Return non-2xx HTTP status for transport, service, or unexpected request failures. The UI offers retry on those failures.

```json
{
  "status": "supported",
  "scenario": "date_range",
  "cause_code": "date-window",
  "most_likely_cause": "Report B excludes September 30.",
  "kpi_comparison": {
    "report_a": 1240,
    "report_b": 1198,
    "unit": "orders"
  },
  "steps": [
    {"id": "scope", "status": "done"},
    {"id": "retrieve", "status": "done"},
    {"id": "plan", "status": "done"},
    {"id": "checks", "status": "done"},
    {"id": "verify", "status": "done"}
  ],
  "checks": [
    {
      "id": "window",
      "name": "Compare September cutoff dates",
      "scenario": "date_range",
      "status": "flagged",
      "result": "42 orders fall on the omitted day.",
      "query": "SELECT COUNT(*) FROM orders WHERE order_purchase_timestamp >= '2018-09-30' AND order_purchase_timestamp < '2018-10-01';",
      "raw_numbers": {"omitted_orders": 42}
    }
  ],
  "evidence": [
    {
      "id": "gap",
      "label": "Orders on the omitted day",
      "value": 42,
      "source": "Order-count check",
      "detail": "The omitted day accounts for the reported gap.",
      "gap_contribution": 42
    }
  ],
  "rules": [
    {
      "id": "count",
      "document": "KPI definitions",
      "snippet": "Count orders by purchase date within the same calendar window.",
      "assumption": true
    }
  ],
  "explanation": "Report B omits 42 orders. [Rule 1] [Check 1]",
  "limitations": ["This investigation covers the supplied September reports."]
}
```

| Field | Type and meaning |
| --- | --- |
| `status` | `supported`, `hypothesis`, `insufficient_evidence`, or `out_of_scope`. Use supported only when evidence substantiates the stated cause. Use hypothesis for a tentative cause and insufficient evidence when the available inputs cannot establish a cause. |
| `scenario` | `date_range`, `status_filter`, `duplicates`, or `outside_scope`. Omit if unclassified. |
| `cause_code` | Stable string for comparison with the editable answer key. The UI does not infer this from prose. |
| `most_likely_cause` | Plain text. For insufficient evidence, describe the missing information if useful. |
| `kpi_comparison` | Object with finite numbers `report_a` and `report_b`, and optional string `unit`. The UI calculates the absolute difference and percentage relative to the magnitude of Report B. It omits the percentage for a zero baseline and the bars for negative values. |
| `steps` | Array of objects with string `id` from the example and status `done`, `failed`, or `skipped`. Supply only verified step states. Missing states are shown as unavailable when the response arrives. Live mode uses a single JSON response. |
| `checks` | Array of check objects. Text fields `id`, `name`, `result`, `query` are strings. `scenario` uses the scenario enum. `status` is `pass`, `flagged`, or `inconclusive`. `raw_numbers` is a JSON object keyed by metric. Queries are displayed as text. |
| `evidence` | Array of objects. `id`, `label`, `source`, and `detail` are strings. `value` is a number or string. Only supply numeric `gap_contribution` for non-overlapping contributions in the KPI unit. |
| `rules` | Array of objects with strings `id`, `document`, `snippet` and boolean `assumption`. |
| `explanation` | Plain text. Optional references use one-based array positions, for example `[Rule 1]` and `[Check 1]`. |
| `limitations` | Array of plain-text strings describing missing data or checks that could not be verified. |

Any field or nested field may be omitted or null in the UI. A missing status is displayed as unavailable. Missing evidence, numbers, rules, explanations and limitations have explicit empty states. The backend should supply status and scenario whenever known. All response text is rendered as text.

## Evaluation fixtures

`sample-findings.json` stores each case's `id`, `scenario`, `input`, `expected` answer key, and `result` used only by the mock. Edit `expected.cause_code`, `expected.status`, `expected.check_ids`, and `expected.evidence_ids` to describe the desired result. The browser compares the returned IDs and checks for an explanation. Human review is needed to judge whether the prose is actually supported by the evidence. No separate test endpoint is needed.

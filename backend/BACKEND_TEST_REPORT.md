# DataTrace AI — Backend Integration Test Report

**Version under handoff:** 1.2.0 | **Date:** 28 November 2026 | **Scope:** Backend & Integration

## Summary

The locally installed v1.2.0 passed the original 32-test handoff suite, 21 backend regression assertions, a database health check, and one live end-to-end status-filter investigation with explicit instructions to perform both verification checks. These results support local backend handoff, not a claim that every live model run or the frontend is reliable.

## v1.2.0 results

| Check | Observed result |
|---|---|
| Swagger version | 1.2.0 displayed (user confirmation) |
| Health | HTTP service healthy, read-only database available, model key configured |
| Original handoff suite | 32/32 tests passed, 18.560 seconds |
| Backend regression | 21/21 assertions passed, `BACKEND REGRESSION: PASS` |
| Live status-filter investigation | Answered, completed, sufficient, validated model report |
| Live verification flag | true in the successful TestClient process |

The 53 total represents 32 unittest cases plus 21 regression assertions, not 53 live model evaluations. Regression checks covered valid report/cause, missing verified evidence, fallback/evidence retention, partial execution, sanitized errors, failure, more checks, top-level and nested identifier suppression, health, OpenAPI, invalid input, API failure and recovery. Error scenarios were simulated; they do not establish resilience to every real provider outage. The regression script was run interactively, not yet committed as an automated test file.

## Live end-to-end evidence

Successful request used the same database snapshot, January 2018 purchase dates and `COUNT(DISTINCT order_id)` in both reports; explicit guidance requested `verify_discrepancy` and `check_status_filter`.

| Metric | Result |
|---|---:|
| All statuses | 7,269 |
| Delivered | 7,069 |
| Difference | 200 |
| Shipped | 74 |
| Unavailable | 48 |
| Canceled | 34 |
| Processing | 29 |
| Invoiced | 15 |

Both tools agreed on the counts and excluded statuses. The response was HTTP 200, `status: answered`, `execution_status: completed`, `evidence_status: sufficient`, `report_validation: {"valid":true}`, `most_likely_cause: status_filter`, `report_source: model`. The health flag became true.

## Earlier live attempts and known issues

1. Both reports initially used `COUNT(*)`. The verification contract rejected that status comparison as unsupported; the basic status check still produced 7,269 and 7,069. One attempt had valid model report metadata but the backend correctly withheld acceptance without a verified calculation.
2. Another attempt produced incorrect model breakdown labels (shipped 48 instead of 74; canceled 29 instead of 34; unavailable 34 instead of 48). Report validation rejected the text and the backend returned computed evidence only.
3. After correcting both counting methods to distinct, `verify_discrepancy` returned verified facts, but the independent basic check did not run. The graph returned `more_checks_needed`, with stop reason `no_more_checks`. The backend preserved the facts without confirming a cause. The agent prompt and cross-check logic require independent confirmation; the router stops when the plan is empty. Why the planner did not schedule another check is not fully established.
4. Explicit tool guidance produced the successful run documented above. This demonstrates the integration path, but does not resolve automatic planning reliability. Agent/Workflow owners should review planning and rerun natural-language cases without explicit tool guidance. Do not weaken backend acceptance conditions to hide this issue.

## Earlier version coverage (not a v1.2.0 live certification)

Earlier v1.1.0 testing covered status/date differences, matching settings, missing context, conflicting evidence, unsupported comparison, combined status/date discrepancy (451; correct evidence, report fallback), and synthetic duplicate scenarios 3 and 8 (10 and 25 extra rows). Both duplicate scenarios passed through FastAPI with validated live reports in v1.1.0. The original offline/handoff suite was rerun on v1.2.0; the full earlier live matrix was not rerun on v1.2.0. Synthetic duplicates were isolated in memory; the original database was not intentionally modified.

## Reproduction

From the repository root in the configured virtual environment:

```powershell
python -m unittest discover -s tests -p "test_handoff.py" -v
python -m uvicorn backend.main:app --reload
```

See `BACKEND_API.md` for the successful live request and health semantics. Live tests require a configured Gemini key and can consume API quota. A separate TestClient process does not change the health flag of a running Uvicorn process.

## Handoff scope and limitations

Deliver `backend/main.py` and these two documentation files on an independent backend branch. No agent, workflow, RAG, data or frontend code changes are included in this handoff. Results are based on the terminal output reported by the developer and inspection of the available backend source; this report does not claim a new independent execution of the live tests. Local development CORS and filtered responses are not a production security certification. Frontend adoption, full live regression matrix, automatic planning reliability, persistent backend regression tests, and final repository merge remain pending. Review dependency declarations so a clean checkout can install FastAPI/Uvicorn/TestClient requirements; do not overwrite the team's existing requirements blindly.

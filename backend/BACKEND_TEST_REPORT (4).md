# DataTrace AI — Backend Integration Test Report

**Version under handoff:** 1.2.2 | **Date:** 28 November 2026 | **Scope:** Backend & Integration

## Summary — v1.2.2

The backend now blocks acceptance when an unresolved primary verification conflict exists. The developer reported 11/11 new conflict unit tests (0.057 s), 32/32 original tests (10.623 s), 21/21 backend regression assertions and 8/8 dual-path scenario checks passing locally. The total 72 combines tests, assertions and scenario checks with overlapping coverage, not 72 live investigations. No Gemini call was required by these regression checks.

| v1.2.2 check | Observed result |
|---|---|
| Version import | 1.2.2 |
| Conflict suite | 11/11 PASS |
| Original suite | 32/32 PASS |
| Backend regression | 21/21 PASS |
| Dual-path scenarios | 8/8 PASS |
| Live Gemini on v1.2.2 | Not rerun |
| Combined integration with updated Agent | Pending |

### Conflict review correction

Reported A/B = 7469/7269; calculated A/B = 7269/7069. Both gaps equal 200. In the simulated test the upstream evidence was sufficient and model validation was true, but primary verification returned conflicting_evidence. The backend rejected the report with report_not_verified and a null cause while retaining available evidence. The 11 tests cover wrong totals with equal gap, missing comparison identity, wrong later counts, changed comparison, failed retry, conflict after verification, exact later resolution, accepted primary and basic paths, invalid report, and the HTTP conflict outcome.

Resolution requires a subsequent successful verified result for the exact original comparison and matching original counts and signed difference. The backend continues to use the Agent's internal `_basic_findings` helper for basic-only acceptance; the helper's count/settings validation remains an Agent-owner task. The guard does not establish correctness of basic-only cases where no conflict is emitted. No Agent, RAG, workflow, data or frontend implementation was modified.

The persistent suite is `tests/test_backend_conflicts.py`. Run it with `python -m unittest discover -s tests -p "test_backend_conflicts.py" -v`. The earlier interactive regression scripts are not included as persistent test files. Before merging, rerun the suites against the updated Agent and test the wrong-count and valid paths end to end.

## Historical v1.2.1 summary

The locally installed v1.2.1 restores the agent's basic-check acceptance path while retaining the primary verification path. Observed terminal results: 32 original unit tests, 21 backend regression assertions, eight dual-path scenario checks, and two successful live investigations with explicit tool guidance. These are local handoff results, not certification of all live scenarios or frontend behavior.

## v1.2.1 results

| Check | Observed result |
|---|---|
| Version | 1.2.1 |
| Original handoff suite | 32/32, 19.109 seconds |
| Backend regression | 21/21 assertions |
| Dual verification and safety | 8/8 scenario checks |
| Basic-only simulation | PASS |
| Live primary path | HTTP 200, answered, sufficient, valid, status_filter |
| Live basic path | HTTP 200, answered, sufficient, valid, status_filter |
| Health after live primary test | agent_live_verified true |

The 61 count combines tests, assertions and scenario checks, not 61 distinct live investigations. The additional basic-only simulation overlaps this coverage. The eight checks cover primary verification, basic verification, missing evidence, invalid report, fallback, more checks, insufficient evidence and execution failure.

### Review correction

Version 1.2.0 incorrectly required a verified primary calculation even when the original agent supported a validated basic-check report. Version 1.2.1 reuses the existing internal `_basic_findings` function without changing agent code. In the live basic-path case, shipped = 74 and canceled = 34 (requested difference 40); primary verification returned unsupported_comparison, while the basic status tool reproduced both counts and the model report passed validation. Its own difference of 7195 is all orders minus shipped, not the requested comparison. The backend returned answered and status_filter. The primary path was also rerun with all 7269 versus delivered 7069 and both tools agreed on 200.

The basic-check helper's existing acceptance rules are inherited, not independently strengthened by the backend; multi-finding cases, other live basic causes, and the full natural-language scenario matrix were not rerun. Explicit tool guidance was used in both live v1.2.1 checks.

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

1. Both reports initially used `COUNT(*)`. The verification contract rejected that status comparison as unsupported; the basic status check still produced 7,269 and 7,069. One attempt had valid model report metadata but the v1.2.0 backend withheld acceptance under its then overly restrictive primary-only rule.
2. Another attempt produced incorrect model breakdown labels (shipped 48 instead of 74; canceled 29 instead of 34; unavailable 34 instead of 48). Report validation rejected the text and the backend returned computed evidence only.
3. After correcting both counting methods to distinct, `verify_discrepancy` returned verified facts, but the independent basic check did not run. The graph returned `more_checks_needed`, with stop reason `no_more_checks`. The backend preserved the facts without confirming a cause. The agent prompt and cross-check logic require independent confirmation; the router stops when the plan is empty. Why the planner did not schedule another check is not fully established.
4. Explicit tool guidance produced the successful run documented above. This demonstrates the integration path, but does not resolve automatic planning reliability. Agent/Workflow owners should review planning and rerun natural-language cases without explicit tool guidance. The v1.2.1 correction supports the existing basic-check path without removing the evidence and report gates; automatic planning remains a separate issue.

## Earlier version coverage (not a v1.2.0 live certification)

Earlier v1.1.0 testing covered status/date differences, matching settings, missing context, conflicting evidence, unsupported comparison, combined status/date discrepancy (451; correct evidence, report fallback), and synthetic duplicate scenarios 3 and 8 (10 and 25 extra rows). Both duplicate scenarios passed through FastAPI with validated live reports in v1.1.0. The original offline/handoff suite was rerun on v1.2.0; the full earlier live matrix was not rerun on v1.2.0 or v1.2.1. Synthetic duplicates were isolated in memory; the original database was not intentionally modified.

## Reproduction

From the repository root in the configured virtual environment:

```powershell
python -m unittest discover -s tests -p "test_handoff.py" -v
python -m uvicorn backend.main:app --reload
```

See `BACKEND_API.md` for the successful live request and health semantics. Live tests require a configured Gemini key and can consume API quota. A separate TestClient process does not change the health flag of a running Uvicorn process.

## Handoff scope and limitations

Deliver `backend/main.py`, `tests/test_backend_conflicts.py` and these two documentation files on an independent backend branch. No agent, workflow, RAG, data or frontend code changes are included in this handoff. Results are based on the terminal output reported by the developer and inspection of the available backend source; this report does not claim a new independent execution of the live tests. Local development CORS and filtered responses are not a production security certification. Frontend adoption, full live regression matrix, automatic planning reliability, persistent backend regression tests, and final repository merge remain pending. Review dependency declarations so a clean checkout can install FastAPI/Uvicorn/TestClient requirements; do not overwrite the team's existing requirements blindly.

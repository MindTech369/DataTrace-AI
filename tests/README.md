# Tests and Evaluation

This folder documents validation of the SQL/Python investigation
tools, knowledge retrieval, and RAG explanations.

## Checks performed

- Input validation for dates, order statuses, and table names.
- SQL calculations checked against independent Pandas calculations
  where applicable.
- Knowledge loading and retrieval of relevant investigation rules.
- Citation-ID validation and manual review of generated answers.
- Setup and evidence-preview execution.
- Pre-generation checks for missing report context and evidence.

## Eight-scenario evaluation

| # | Scenario | Expected result | Recorded outcome |
|---|---|---|---|
| 1 | Status filter | 7,269 vs. 7,069 orders; difference: 200. | Accepted for this case. |
| 2 | Date boundary | 7,069 vs. 6,818 delivered orders; difference: 251. | Accepted for this case. |
| 3 | Duplicate records | 7,079 rows vs. 7,069 distinct IDs; 10 extra rows. | Accepted with a minor note about an unnecessary limitation. |
| 4 | Different month | February: 6,728 vs. 6,555 orders; difference: 173. | Accepted with a minor note about unsupported status-history commentary. |
| 5 | Combined causes | Difference: 451 = 200 non-delivered orders + 251 delivered orders purchased on January 31, without overlap. | Correct explanation; exceeded the word limit and used “independence” instead of “non-overlap.” |
| 6 | No discrepancy | 7,069 vs. 7,069 orders; difference: zero. | Accepted with a minor note about individual rule citations. |
| 7 | Missing report context | Request report B's unknown status filter without inferring a cause. | Two model attempts failed. Subsequent deterministic guard checks passed. |
| 8 | Different duplicate count | 7,094 rows vs. 7,069 distinct IDs; 25 extra rows; KPI unchanged. | Correct explanation, accepted after an explicit citation correction. The raw response failed citation validation. |

These are controlled component-level evaluations, not eight
unqualified RAG passes or a complete end-to-end agent evaluation.

The earlier insufficient-information test omitted all report
settings and computed evidence. Scenario 7 is a separate test
with partial report settings and an unknown report B status filter.

## Improvements and observed failures

### Missing-context guard

Scenario 7 exposed unsupported causal claims despite prompt
instructions. A prompt revision did not resolve the failure.

A deterministic check was added to rag_answer.py before the
model request. It raises MissingReportContextError when tested
required status-filter context or computed evidence is missing.

Recorded checks confirmed that:

- The incomplete scenario 7 input was blocked before an API call.
- An unknown report filter was blocked even when evidence was present.
- Missing evidence was blocked with otherwise complete report settings.
- Complete scenarios 4–6 reached the API boundary using a test client,
  without sending actual API requests.

These results establish the tested guard behavior, not improved
model reasoning or comprehensive input-schema validation.

Calling applications must catch MissingReportContextError and
present the clarification request to the user.

### Scenario 8 citation correction

The original answer used the unsupported alias [RULE-03] alongside
the correct supplied chunk ID.

The redundant alias was removed through an explicit post-generation
edit. The original answer and corrected version were both preserved.

This was not an automatic citation-repair feature or an unmodified
model response passing validation.

## Saved evaluation records

The evaluation/ folder contains:

- rag_review_*.json: original four-case reviews.
- scenario_04_*.json through scenario_08_*.json: extended evaluations,
  including failed attempts, guard checks, and documented corrections.
- eight_scenario_summary.csv: consolidated scenario summary.
- eight_scenario_summary.json: consolidated summary with scope notes.

Use the consolidated summary to locate the records used for each
scenario. Earlier reports and failed attempts are retained for comparison.

Saved JSON records are evidence snapshots, not executable tests.

Other team evaluation files, including prompt-injection results,
have a separate scope and are not included in the eight-scenario summary.

## Limitations

- Results cover controlled cases, not every possible question.
- Valid citation IDs do not prove that every claim is supported.
- Generated answers may vary between requests.
- Evaluations span different prompt and code versions.
- Earlier model cases were not all rerun after the scenario 7 changes.
- Guard checks cover specific missing-context conditions.
- Synthetic duplicates were confined to separate test tables/databases.
- The original orders table and KPI definition were unchanged.
- These checks do not establish full-system correctness.

## Integration status

Before the latest changes, check_setup.py and the preview mode of
run_example.py passed on a downloaded copy of the team repository
using the developer's existing Python environment.

The extended scenario evaluations and guard checks were performed
in the standalone local project.

Verification of the latest changes in the team repository remains
pending. Testing in another team member's environment and end-to-end
agent/interface testing are not established by these records.

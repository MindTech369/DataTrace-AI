# Tests and Evaluation

This folder documents validation of the data investigation tools,
knowledge retrieval, model contracts, and controlled explanations.

SQL calculates the evidence, the retriever selects relevant rules,
and controlled rendering produces the final explanation. Optional
model JSON is validated against the computed facts and required
reference IDs before rendering.

## Eight controlled scenarios

| # | Scenario | Verified reference | Reviewed outcome |
|---|---|---|---|
| 1 | Status filter | 7,269 − 7,069 = 200 | Calculation, retrieval, live model contract and rendered explanation accepted for this case. |
| 2 | Date boundary | 7,069 − 6,818 = 251 | Calculation, retrieval, live model contract and rendered explanation accepted for this case. |
| 3 | 10 duplicate rows | 7,079 rows; 7,069 distinct IDs; 10 extra rows | Synthetic-fixture calculation, retrieval, live model contract and rendered explanation accepted for this case. |
| 4 | Different month | February: 6,728 − 6,555 = 173 | Calculation, retrieval, live model contract and rendered explanation accepted for this case. |
| 5 | Combined causes | 7,269 − 6,818 = 200 + 251 = 451 | Disjoint contributions verified; retrieval, live model contract and rendered explanation accepted for this case. |
| 6 | No discrepancy | 7,069 = 7,069; difference zero | Matching counts and selected IDs verified; retrieval, live model contract and rendered explanation accepted for this case. |
| 7 | Missing report context | Unknown Report B status requires clarification | Guard correctly requested the missing filter without a model call. |
| 8 | 25 duplicate rows | 7,094 rows; 7,069 distinct IDs; 25 extra rows | Synthetic-fixture calculation, retrieval, live model contract and rendered explanation accepted for this case. |

Independent reference results were calculated from the original CSV
with Pandas. SQLite and CSV values matched in order ID, recorded
status, and purchase timestamp.

Synthetic duplicate fixtures existed only in temporary in-memory
databases. The original database was not modified.

The combined contributions are disjoint under the specified
status-first decomposition. This does not establish statistical
independence or imply that arbitrary filters never overlap.

## Repeatable offline checks

Run these commands from the repository root:

```powershell
py -m unittest discover -s tests -p "test_*.py" -v
py evaluate.py
```

These commands do not send OpenAI requests.

Automated tests cover incorrect numerical contributions, unsupported
citations, additional model prose, missing filters, conflicting counts,
invalid timestamps, conflicting duplicated IDs, knowledge changes,
bounded repairs, exact typed values, and unchanged source data.

Model-path unit tests use a simulated client. Their results are
separate from the live API evaluation.

## Final verification — 24 November 2026

The handoff version passed 32 automated tests on the developer's
Windows environment. After correcting database connection cleanup,
the tests and offline evaluation completed without the previously
observed ResourceWarning messages.

In the successful live evaluation run, seven complete scenarios
passed model-contract validation on their first attempt within
that run. Scenario 7 requested missing context without calling
the model.

The saved final explanations were reviewed by the assistant for
numerical accuracy, consistency with the recorded evidence,
relevant citations, and appropriate limitations. They were accepted
for these controlled cases.

A minor wording clarification was recorded: “Both ends are excluded”
refers to the end dates of the two reporting periods. Both periods
include their start date and exclude their end date.

Evaluation record:
`evaluation/current/evaluation_20261124_064700_761370.json`

Review record:
`evaluation/current/final_handoff_review_20261124_065656_671318.json`

The earlier failed run remains preserved separately. Historical
failures are not reclassified as successful results.

## Saved reports

- `evaluation/history/`: historical mixed-version evaluations,
  including failures and documented manual corrections.
- `evaluation/current/`: timestamped evaluations and reviews
  of the current handoff implementation.
- `rag_final_evaluation.ipynb`: the supported evaluation notebook.

Saved JSON records are evidence of recorded runs, not executable
tests. Keep each evaluation's version and source fingerprints.

## Limitations and integration status

These results cover eight controlled workflows, not eight
unrestricted model-generated answers.

The final explanation is produced by controlled evidence rendering.
The model returns structured data checked against supplied computed
facts and required reference IDs. This checks agreement with those
facts; it is not an independent verification of source truth.

Retrieval coverage does not establish general retrieval precision.
Correctness remains conditional on source data and explicit report
settings. Unsupported comparisons may be refused.

Recorded delivered status does not establish that delivery occurred
by the reporting-period end.

Verification on another team member's environment and end-to-end
integration with the agent and interface remain pending.
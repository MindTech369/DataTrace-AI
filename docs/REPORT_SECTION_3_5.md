## 3.5 Testing and Improvements — Eight Controlled Scenarios

Eight controlled workflows were evaluated at the data calculation,
retrieval, and explanation-rendering component level. SQLite values
were compared against the original CSV, and reference counts and
order-ID membership sets were calculated independently using Pandas.

The implementation uses controlled answer rendering. An optional
model returns a typed JSON contract checked against computed facts
and required reference IDs before rendering. Final explanations are
not unrestricted model-generated prose.

### Evaluation results

| # | Scenario | Verified result | Reviewed outcome |
|---|---|---|---|
| 1 | Status filter | 7,269 vs. 7,069 orders; difference: 200 | Calculation, retrieval, live model contract, and rendered explanation accepted for this case. |
| 2 | Date boundary | 7,069 vs. 6,818 delivered orders; difference: 251 | Calculation, retrieval, live model contract, and rendered explanation accepted for this case. |
| 3 | Duplicate records | 7,079 rows vs. 7,069 distinct IDs; 10 extra rows | Synthetic-fixture calculation, retrieval, live model contract, and rendered explanation accepted for this case. |
| 4 | Different month | February: 6,728 vs. 6,555 orders; difference: 173 | Calculation, retrieval, live model contract, and rendered explanation accepted for this case. |
| 5 | Combined causes | Difference: 451 = 200 status exclusions + 251 date exclusions | Ordered, disjoint contributions and their union verified; retrieval, live model contract, and rendered explanation accepted for this case. |
| 6 | No discrepancy | Both reports count 7,069 orders; difference: zero | Identical selected IDs and counts verified; retrieval, live model contract, and rendered explanation accepted for this case. |
| 7 | Missing report context | Report B's status filter is unknown | The guard requested the missing filter without inferring a cause or calling the model. |
| 8 | Different duplicate count | 7,094 rows vs. 7,069 distinct IDs; 25 extra rows | Synthetic-fixture calculation, retrieval, live model contract, and rendered explanation accepted for this case. |

On 24 November 2026, the handoff version passed 32 automated tests
on the developer's Windows environment. After correcting database
connection cleanup, the tests and offline evaluation completed
without the previously observed ResourceWarning messages.

In the successful live evaluation run, seven complete scenarios
passed model-contract validation on their first attempt within
that run. Scenario 7 was blocked before generation because required
context was missing. An earlier failed live run remains preserved
separately.

The assistant reviewed the saved final explanations for numerical
accuracy, consistency with recorded evidence, relevant citations,
and appropriate limitations. They were accepted for these controlled
cases.

A minor wording clarification was recorded: “Both ends are excluded”
refers to the two reporting-period end dates. Both periods include
their start date and exclude their end date.

### Improvements

Historical free-form model attempts sometimes inferred unsupported
causes, misstated a numerical contribution, or used incorrect reference
identifiers. Structural validation alone was therefore insufficient.

The revised pipeline computes evidence from the database, verifies
knowledge content and required retrieval coverage, and produces
controlled explanatory wording. Model output must match the expected
typed facts and reference IDs; mismatches and additional prose are
rejected.

The model is supplied with the expected contract. Passing this check
demonstrates agreement with that contract, not independent discovery
or verification of the underlying facts.

Regression tests cover incorrect numerical contributions, unknown
filters, conflicting reported counts, citation errors, additional
model prose, knowledge changes, conflicting duplicated records,
bounded repairs, and unchanged source data. Model-path unit tests
use a simulated client and are distinguished from live API tests.

Failed attempts and documented manual corrections remain available.
They are not reclassified as successful results.

### Saved evaluation evidence

Implementation version: `datatrace-grounded-handoff-1`

- Successful live evaluation:
  `tests/evaluation/current/evaluation_20261124_064700_761370.json`
- Final review:
  `tests/evaluation/current/final_handoff_review_20261124_065656_671318.json`
- Offline evaluation after connection cleanup:
  `tests/evaluation/current/evaluation_20261124_064445_121013.json`

### Limitations and integration status

These results cover eight controlled workflows, not eight unrestricted
model-answer passes or a complete end-to-end agent evaluation.

Retrieval coverage does not establish general retrieval precision.
Correctness remains conditional on source data and explicit report
settings. Unsupported comparisons may be refused.

The combined contributions are disjoint under the specified
status-first decomposition. This does not establish statistical
independence or imply that arbitrary filters never overlap.

Synthetic duplicate fixtures were confined to temporary in-memory
databases. The original database and KPI definition were unchanged.
Recorded delivered status does not establish delivery by the end
of the reporting period.

Verification on another team member's environment and integration
with the independently developed agent and interface remain pending.
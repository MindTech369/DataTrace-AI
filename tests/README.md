# Tests and Evaluation

This folder documents validation of the data investigation
tools and RAG responses.

## Local checks completed

- Input validation for dates, order statuses, and table names.
- SQL calculations for status filters, date ranges, and duplicates.
- Knowledge loading and retrieval of relevant investigation rules.
- Validation of citation IDs in generated answers.
- Standalone setup and evidence-preview execution.

## RAG evaluation cases

| Case | Expected result |
|---|---|
| Status filter | 7,269 total orders versus 7,069 delivered orders; difference: 200 |
| Date range | 7,069 versus 6,818 delivered orders; difference: 251 |
| Synthetic duplicates | 7,079 rows versus 7,069 unique orders; 10 extra rows |
| Insufficient information | State that the cause cannot be determined and request missing details |

## Saved evaluation reports

The evaluation/ folder is intended to store JSON snapshots
of test inputs, generated answers, and review results.

These files are saved evaluation records, not executable tests.
Use the latest timestamped report for the revised review.
Earlier reports are retained for comparison.

## Limitations

- Evaluation covers four controlled cases.
- Valid citation IDs do not guarantee that every claim
  is supported by its cited source.
- Generated answers may vary between requests.
- The revised duplicate-case answer retained a minor
  unnecessary limitation noted during review.
- These checks do not establish full-system correctness.

## Integration status

Checks were completed in the standalone local project.
Execution checks for the team repository structure are pending.
End-to-end testing with the agent and interface is also pending.

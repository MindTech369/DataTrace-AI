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

The evaluation/ folder contains JSON snapshots of test
inputs, generated answers, and review results.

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

check_setup.py and the preview mode of run_example.py passed
on a downloaded copy of the team repository using the
developer's existing Python environment.

No OpenAI request was sent during these checks.
Paid RAG generation was evaluated previously in the standalone
project and was not repeated after reorganizing the files.

Testing on another team member's environment and end-to-end
testing with the agent and interface remain pending.

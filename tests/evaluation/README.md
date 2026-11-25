# Evaluation Records

## Start here — current handoff

Version: `datatrace-grounded-handoff-1`

- [Successful live evaluation](current/evaluation_20261124_064700_761370.json)
- [Final review](current/final_handoff_review_20261124_065656_671318.json)
- [Offline evaluation after connection cleanup](current/evaluation_20261124_064445_121013.json)

Seven complete scenarios passed live model-contract validation.
Scenario 7 correctly requested missing context without a model call.
The final controlled explanations were reviewed and accepted for
these specific cases.

Final prose is produced by controlled evidence rendering.
These results are not eight unrestricted model-answer passes.

## Other current-version runs

Other files in current/ retain earlier runs, including the failed
live evaluation:

`current/evaluation_20261124_064629_714621.json`

Keep these records for traceability. Use the successful evaluation
and its separate final review together when assessing the handoff.
The evaluation's original pending-review status is preserved.

## Historical RAG evaluations

The older scenario_*, rag_review_*, and eight_scenario_summary.*
files in this directory describe previous implementations.
They are retained as history, not as the final handoff results.

## Separate team evaluations

prompt_injection_results.json and external_injection_results.json
are separate team evaluation records. Their presence does not
establish that the updated RAG component passed those tests.

## Pending integration checks

Another team member's environment and end-to-end agent/interface
integration still require verification.

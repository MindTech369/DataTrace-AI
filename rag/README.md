# RAG Module

Retrieves KPI definitions, data dictionary entries, and
investigation rules to support evidence-based explanations
of differences between reports.

## Files

- retrieval.py: Retrieves relevant documentation using
  TF-IDF and cosine similarity.
- rag_answer.py: Checks required context, generates explanations,
  and validates citation IDs.
- knowledge_base/: Stores the project documentation.

## Workflow

1. SQL/Python tools calculate the investigation evidence.
2. The retriever selects relevant documentation and includes
   the required KPI definition.
3. The generation module validates the question and references,
   then checks for missing report context and computed evidence.
4. If the checks pass, the language model explains the supplied results.
5. The code validates citation IDs in the generated response.

The language model does not execute SQL itself.
Tool selection is not automated by this module.

## Missing-context handling

generate_answer raises MissingReportContextError before an API
request when the guard detects missing required status-filter
context or missing computed evidence.

An unknown report filter must not be interpreted as "all"
or "delivered". The KPI definition describes the required
calculation, not an unknown report's actual settings.

The caller must catch MissingReportContextError and present
the clarification request to the user. It should not retry
generation with guessed settings.

The guard covers specific input formats and missing-context
conditions. It is not comprehensive schema validation and
does not verify that supplied evidence is correct.

## Evaluation

Eight controlled scenarios were evaluated across the data tools,
retrieval, and answer-generation components:

- Status-filter differences.
- Purchase-date boundary differences.
- Synthetic duplicate records.
- A different reporting month.
- Combined status-filter and date-range differences.
- Matching reports with no count discrepancy.
- Missing report B status-filter context.
- A different number of synthetic duplicate rows.

Outcomes were mixed:

- Scenarios 1–2 were accepted for those cases.
- Scenarios 3–6 were accepted with documented minor notes.
- Scenario 7 failed in two model attempts. A deterministic
  pre-generation guard was added and passed the recorded checks.
- Scenario 8 produced a correct explanation but failed citation
  validation. It was accepted after an explicit, documented
  citation edit; the original response was preserved.

These results are not eight unqualified RAG passes.

See ../tests/README.md and ../tests/evaluation/ for the
evaluation records and consolidated eight-scenario summary.

## Citation validation

The code checks citation IDs against the supplied references
and permitted evidence fields.

This validates reference identifiers, not whether every claim
is supported by its cited source.

The scenario 8 citation correction was a documented
post-generation edit. Automatic citation repair is not
implemented by this module.

## Limitations

- Results cover controlled cases, not every possible question.
- Generated answers may vary between requests.
- Prompt instructions alone did not reliably prevent unsupported
  causal claims in the missing-context tests.
- Evaluations span different prompt and code versions.
- Earlier model cases were not all rerun after the guard changes.
- Recorded delivered status does not establish delivery
  by the reporting-period end.
- Synthetic duplicate data is for testing only.

## Integration status

Before the latest changes, knowledge retrieval and RAG module
import passed on a downloaded copy of the team repository.

Extended scenario evaluations and guard checks were performed
in the standalone local project. Verification of the latest
changes in the team repository remains pending.

The calling agent or backend must handle MissingReportContextError.
End-to-end agent/interface behavior and execution in another
team member's environment are not established by these evaluations.

The example successfully assembled SQL evidence and references.
Paid answer generation was tested previously in the standalone
project and was not repeated after reorganizing the files.

Agent and interface integration testing remains pending.

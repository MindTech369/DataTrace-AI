# DataTrace AI

An intelligent system that investigates conflicting business metrics,
identifies potential root causes, and provides evidence-based explanations.

## Project Overview

DataTrace AI helps analysts understand why the same business KPI may
produce different values across reports or queries.

## Key Features

- Investigating discrepancies in business metrics.
- Retrieving KPI definitions and business rules using RAG.
- Running predefined data checks using SQL and Python.
- Identifying potential root causes with supporting evidence.
- Providing controlled, evidence-based explanations for supported comparisons.

## Technologies

- Python
- LangGraph
- Retrieval-Augmented Generation (RAG)
- SQL
- Pandas

## Data Tools and RAG Component

The current component calculates evidence from SQLite, retrieves relevant
project rules, and assembles a controlled explanation.

An optional model returns structured JSON checked against the computed
facts and required reference IDs before rendering. Final prose is produced
programmatically; unrestricted model prose is not published.

Missing required report context is rejected rather than inferred.
Unsupported comparisons may be refused.

The component does not perform agent planning or automatic tool selection.
See the [Integration contract](docs/INTEGRATION.md) for the supported
request format, response statuses, and changes from the previous API.

## Running the Component

Run commands from the repository root.

### Install dependencies

```powershell
py -m pip install -r requirements.txt
```

On systems using the `python` command instead of the Windows launcher,
replace `py` with `python`.

### Check setup

```powershell
py check_setup.py
```

Checks database access, the January baseline, knowledge integrity,
retrieval, and controlled explanation rendering.

### Run an investigation without a model request

```powershell
py run_example.py
```

The default case compares January all-status and delivered-order counts:
7,269 versus 7,069, with a difference of 200.

To inspect another supported evaluation case:

```powershell
py run_example.py --scenario 5
```

Scenario 5 explains the combined difference of 451 as 200 status
exclusions plus 251 date exclusions, without overlap under the
specified status-first decomposition.

Neither command sends an OpenAI request.

### Run automated tests and offline evaluation

Run these commands separately:

```powershell
py -m unittest discover -s tests -p "test_handoff.py" -v
py evaluate.py
```

These commands run the handoff regression tests and eight controlled
workflows without OpenAI requests. They do not replace separate agent,
interface, or security tests maintained by the team.

Evaluation records are saved under `tests/evaluation/current/`.
Synthetic duplicate fixtures use temporary in-memory databases;
the original database is not modified.

### Optional live model-contract evaluation

```powershell
py -m pip install -r requirements-model.txt
py evaluate.py --generate
```

This attempts seven paid API requests, one for each complete scenario.
Scenario 7 requests missing context without calling the model.
SDK retries and model repair requests are disabled in this evaluation command.

For one case only:

```powershell
py run_example.py --scenario 5 --generate
```

An OpenAI API key and available API credit are required. The scripts use
`OPENAI_API_KEY` if set, or prompt with hidden input. Do not commit API keys
to the repository.

The model is supplied with the expected structured contract. Successful
validation checks agreement with the computed facts and required reference
IDs; it is not independent verification of source truth or unrestricted
model reasoning.

### Evaluation notebook

The supported notebook is
[rag_final_evaluation.ipynb](tests/rag_final_evaluation.ipynb).

Install its dependencies with:

```powershell
py -m pip install -r requirements-notebook.txt
```

The notebook's live-model switch is `False` by default.
Older notebooks are historical experiments, not setup instructions.

## Validation Status — 24 November 2026

The local handoff implementation passed 32 automated tests and all eight
offline scenario checks on the developer's Windows environment using
Python 3.13.

SQLite and CSV values matched in order ID, recorded status, and purchase
timestamp. Scenario reference calculations were independently checked
using Pandas.

In the successful live evaluation run:

- Seven complete scenarios passed model-contract validation.
- Scenario 7 correctly requested the unknown report status filter
  without a model call.
- The assistant reviewed the saved controlled explanations and accepted
  them for these specific cases, with a minor date-boundary wording note.
- Earlier failed attempts remain preserved separately.

The downloaded `asayl-rag-handoff` repository branch subsequently passed
the setup check, all 32 handoff tests, and all eight offline scenario
checks on the developer's Windows environment.

### Recorded evidence

- [Successful live model-contract evaluation](tests/evaluation/current/evaluation_20261124_064700_761370.json)
- [Final review](tests/evaluation/current/final_handoff_review_20261124_065656_671318.json)
- [Downloaded repository branch evaluation](tests/evaluation/current/evaluation_20261124_082323_288949.json)

No OpenAI requests were sent during the downloaded-branch verification.
The earlier successful live model-contract evaluation remains a separate
recorded run.

Final explanations use controlled evidence rendering. These results are
not eight unrestricted model-answer passes.

Verification on another team member's environment and end-to-end
integration with the agent and interface remain pending.

## Evaluation Scenarios

1. Status filter.
2. Date boundary.
3. Ten synthetic duplicate rows.
4. Different month.
5. Combined status and date causes.
6. No discrepancy.
7. Missing report context.
8. Twenty-five synthetic duplicate rows.

See [Tests and Evaluation](tests/README.md) and
[Evaluation Records](tests/evaluation/README.md) for results and evidence.

## KPI Scope

Delivered Order Count counts distinct order IDs for orders purchased
within the selected period whose recorded status is `delivered`.

The calculation uses `order_purchase_timestamp`, includes the start date,
and excludes the end date. Recorded delivered status does not establish
delivery by the reporting-period end.

Correctness remains conditional on the source data and supplied report
settings. Controlled-case results do not guarantee correctness for every
possible question.

## Handoff Documentation

- [Integration contract](docs/INTEGRATION.md)
- [Verification record](docs/VALIDATION.md)
- [Example explanations](docs/SAMPLE_ANSWERS.md)
- [Report section 3.5](docs/REPORT_SECTION_3_5.md)
- [Arabic handoff guide](HANDOFF_AR.md)

## Team

MindTech – Samsung Innovation Campus 2026




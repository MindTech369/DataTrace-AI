# DataTrace AI

An AI-assisted system that investigates conflicting business metrics
and provides evidence-based explanations.

## Project Overview

DataTrace AI helps analysts understand why the same business KPI has
different values across reports or queries.

The system combines a LangGraph agent powered by Gemini, predefined
read-only data tools, and retrieval-augmented generation (RAG).
A FastAPI backend connects the web interface to the agent and local
SQLite database.

Users enter a problem description, the settings of both reports, and
a data-source description. The system investigates these settings
against the preloaded Olist dataset. The current interface does not
upload and compare two report files.

The prototype focuses on:
- Status-filter differences.
- Date-range differences.
- Duplicate counting.

## Application Preview

<img width="902" height="696" alt="image" src="https://github.com/user-attachments/assets/49a1b476-0aec-4179-a8e5-bf5803bd9c3b" />


A date-range investigation showing 7,069 versus 6,818 delivered orders.
Two data checks confirm a 251-order difference caused by excluding
January 31.

## How It Works

1. The user describes the discrepancy and report settings.
2. The agent identifies the KPI, dates, filters, and counting methods.
3. Missing essential information triggers a clarification request.
4. RAG retrieves relevant KPI definitions and investigation rules.
5. The agent plans and selects predefined investigation tools.
6. The tools calculate evidence without modifying the source data.
7. The agent reviews the evidence and may request further checks,
   up to three investigation attempts.
8. The agent writes a report, which undergoes code-based validation.
   A code-built fallback is used if report validation repeatedly fails.

## Investigation Tools

| Tool | Purpose |
|---|---|
| `verify_discrepancy` | Verifies supported report comparisons against computed evidence. |
| `check_status_filter` | Checks how order-status filters affect counts. |
| `check_date_range` | Compares counts across reporting periods. |
| `check_duplicates` | Compares row counts with distinct order IDs. |
| `retrieve_rules` | Retrieves relevant KPI definitions and investigation rules. |

Data tools calculate evidence; RAG retrieves rules.
Neither changes the original data.

## Technologies

- Python
- LangGraph
- Gemini
- FastAPI
- SQLite and SQL
- Pandas
- TF-IDF and cosine similarity
- HTML, CSS, and JavaScript

## Running the Application

Run commands from the repository root.

### 1. Create and activate a virtual environment on Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
```

### 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
python -m pip install fastapi uvicorn httpx
```

### 3. Configure Gemini

Create a `.env` file in the repository root:

```dotenv
GOOGLE_API_KEY=your_gemini_api_key
```

Use your own API key. Do not commit `.env` or API keys to GitHub.

### 4. Start the backend

```powershell
python -m uvicorn backend.main:app --reload
```

Keep this terminal open.

### 5. Start the frontend in a second terminal

From the repository root, activate the environment and run:

```powershell
.venv\Scripts\activate
python -m http.server 5173 --bind 127.0.0.1 --directory frontend
```

Open:

http://127.0.0.1:5173/

### Live and Demo Modes

- **Live mode:** sends investigation requests to the FastAPI backend
  and requires a configured Gemini API key.
- **Demo mode:** uses prepared fictional examples to demonstrate
  the interface.

The interface's prepared demo evaluation is separate from the
documented component and agent evaluations.

## Example Live Investigation

Enter the following information in Live mode.

**Problem description**

Why do these two January 2018 Delivered Order Count reports differ?

**Report A details**

7,069 distinct order IDs with recorded status delivered.
Purchase timestamps from 2018-01-01 inclusive to 2018-02-01 exclusive.

**Report B details**

6,818 distinct order IDs with recorded status delivered.
Purchase timestamps from 2018-01-01 inclusive to 2018-01-31 exclusive.

**Data source**

The orders table in the preloaded Olist SQLite database.
Both reports use the same database snapshot.

**Expected reference result**

A difference of 251 orders, explained by Report B excluding January 31.

## Data Tools and RAG Component

The standalone component calculates evidence from SQLite, retrieves
relevant project rules, and assembles a controlled explanation.

Its knowledge base contains three project-defined documents:
- `kpi_definition.md`
- `data_dictionary.md`
- `investigation_rules.md`

Retrieval uses TF-IDF and cosine similarity. This approach runs locally
and suits the small knowledge base, but it may miss similar meanings
expressed with different words.

An optional OpenAI model returns structured JSON checked against
computed facts and required reference IDs before rendering.
In this standalone path, final prose is produced programmatically.

Missing required report context is requested rather than inferred.
Unsupported comparisons may be refused.

The standalone component does not perform agent planning or automatic
tool selection. The integrated LangGraph agent provides those functions
and writes its own report, which is checked by code.

See the [Integration contract](docs/INTEGRATION.md) for the supported
component request format and response statuses.

## Running the Standalone Component

The following commands are separate from running the integrated
web application.

On systems using `python` instead of the Windows launcher, replace
`py` with `python`.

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

### Run component tests and offline evaluation

```powershell
py -m unittest discover -s tests -p "test_handoff.py" -v
py evaluate.py
```

These commands run the handoff regression tests and eight controlled
workflows without OpenAI requests. They do not replace separate agent,
backend, interface, or security tests.

Evaluation records are saved under `tests/evaluation/current/`.

Synthetic duplicate fixtures use temporary in-memory databases;
the original database is not modified.

### Optional live model-contract evaluation

```powershell
py -m pip install -r requirements-model.txt
py evaluate.py --generate
```

This attempts seven paid OpenAI API requests, one for each complete
scenario. Scenario 7 requests missing context without calling the model.

SDK retries and model repair requests are disabled in this evaluation
command.

For one case only:

```powershell
py run_example.py --scenario 5 --generate
```

An OpenAI API key and available API credit are required.
The scripts use `OPENAI_API_KEY` if set, or prompt with hidden input.

This optional OpenAI evaluation is separate from the Gemini-powered
integrated agent.

The model receives the expected structured contract. Successful
validation checks agreement with computed facts and required reference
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

## Component Validation — 24 November 2026

The local handoff implementation passed 32 automated tests and all eight
offline scenario checks on the developer's Windows environment using
Python 3.13.

SQLite and CSV values matched in order ID, recorded status, and purchase
timestamp. Scenario reference calculations were independently checked
using Pandas.

In the successful live component evaluation:
- Seven complete scenarios passed model-contract validation.
- Scenario 7 requested the unknown report status filter without
  a model call.
- Saved controlled explanations were reviewed for numerical consistency,
  references, and limitations.
- Earlier failed attempts remain preserved separately.

The downloaded `asayl-rag-handoff` branch subsequently passed the setup
check, all 32 handoff tests, and all eight offline scenario checks.

No OpenAI requests were sent during that downloaded-branch verification.
The successful live model-contract evaluation is a separate recorded run.

These results are component-level results, not eight unrestricted
model-answer passes.

### Recorded component evidence

- [Successful live model-contract evaluation](tests/evaluation/current/evaluation_20261124_064700_761370.json)
- [Final review](tests/evaluation/current/final_handoff_review_20261124_065656_671318.json)
- [Downloaded repository branch evaluation](tests/evaluation/current/evaluation_20261124_082323_288949.json)

## Integration Status

The frontend/backend integration was merged into `main` through
[Pull Request #23](https://github.com/MindTech369/DataTrace-AI/pull/23).

The interface connects to the FastAPI backend for live investigations.
Live interface examples and the team's agent, backend, and security
evaluation results are documented in the final project report.

Component tests, integrated-agent evaluations, and interface demo
evaluations have different scopes and should not be treated as
interchangeable results.

## Component Evaluation Scenarios

1. Status-filter differences.
2. Date-boundary differences.
3. Ten synthetic duplicate rows.
4. A different reporting month.
5. Combined status and date differences.
6. No discrepancy.
7. Missing report context.
8. Twenty-five synthetic duplicate rows.

See [Tests and Evaluation](tests/README.md) and
[Evaluation Records](tests/evaluation/README.md) for results and evidence.

## KPI Scope and Limitations

Delivered Order Count counts distinct order IDs for orders purchased
within the selected period whose recorded status is `delivered`.

The calculation uses `order_purchase_timestamp`, includes the start date,
and excludes the end date. Recorded delivered status does not establish
delivery by the reporting-period end.

The KPI rules are defined by the project team, not official KPI
definitions supplied by Olist.

The prototype uses one dataset, one KPI, and three discrepancy types.
Correctness depends on the source data and supplied report settings.
Controlled-case results do not guarantee correctness for every question.

## Component Handoff Documentation

- [Integration contract](docs/INTEGRATION.md)
- [Verification record](docs/VALIDATION.md)
- [Example explanations](docs/SAMPLE_ANSWERS.md)
- [Component report section 3.5](docs/REPORT_SECTION_3_5.md)
- [Arabic handoff guide](HANDOFF_AR.md)

## Team

MindTech — Group 13  
Samsung Innovation Campus 2026

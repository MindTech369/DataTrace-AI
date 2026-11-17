# DataTrace AI

An intelligent system that investigates conflicting business metrics, identifies potential root causes, and provides evidence-based explanations.

## Project Overview

DataTrace AI helps analysts understand why the same business KPI may produce different values across reports or queries.

## Key Features

- Investigating discrepancies in business metrics.
- Retrieving KPI definitions and business rules using RAG.
- Running predefined data checks using SQL and Python.
- Identifying potential root causes with supporting evidence.
- Generating clear, evidence-based explanations.

## Technologies

- Python
- LangGraph
- Retrieval-Augmented Generation (RAG)
- SQL
- Pandas

## Running the Data Tools and RAG Example

Run these commands from the repository root.

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

The standalone implementation was developed with Python 3.13.12.

### Check setup

```bash
python check_setup.py
```

Checks the database connection, January baseline calculation,
knowledge retrieval, and RAG module import.

### Preview an investigation

```bash
python run_example.py
```

Displays computed evidence and retrieved references.
Expected January counts: 7,269 versus 7,069; difference: 200.

Neither command above sends an OpenAI API request.

### Generate an explanation (optional)

```bash
python run_example.py --generate
```

Requires an OpenAI API key and available API credit.
Uses OPENAI_API_KEY if set, or prompts for the key.
Do not commit API keys to the repository.

### Validation status

The setup check and evidence preview passed on a downloaded
copy of the team repository using the developer's existing
Python environment.

RAG generation was previously evaluated in the standalone
project on four controlled cases. Paid generation was not
repeated after reorganizing the repository.

Agent and interface integration testing remains pending.

## Team

MindTech – Samsung Innovation Campus 2026





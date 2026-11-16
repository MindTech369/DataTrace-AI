# Frontend

This module provides the user interface for submitting KPI discrepancies and viewing investigation results and evidence-based explanations.

## Run the investigation screen

From the repository root:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory frontend
```

Open [the investigation screen](http://127.0.0.1:8000/). Choose a demo case or enter its problem, then select **Run investigation** and **View details**. The screen uses browser-native HTML, CSS, and JavaScript without a build step.

## Data and integration

The demo matches the submitted text against prepared cases in `sample-findings.json` after normalizing case and whitespace. A matched case contains zero or more findings. Each finding has a type, affected record, description, checks with outcomes, source evidence, and an explanation. Custom problems without a matching case display a demo coverage message.

To connect the live system, confirm the investigation endpoint and method, request and response schemas, and any authentication or polling requirements. Replace the demo lookup in `investigate()` with the live request and map the response to the findings displayed by the screen.

See the [evaluation table](../tests/evaluation.md) for expected answers, observed results, and integration status.

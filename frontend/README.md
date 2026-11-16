# Frontend

This module provides the user interface for submitting KPI discrepancies and viewing investigation results and evidence-based explanations.

## Run the results screen

From the repository root, start a local server:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory frontend
```

Open [the results screen](http://127.0.0.1:8000/). The screen uses browser-native HTML, CSS, and JavaScript without a build step.

## Data source

The screen loads fictional findings from `sample-findings.json`. Each finding has a `type`, `record`, and `description`, with an optional `evidence` array of strings. An empty array displays the empty state.

To connect the backend, confirm the findings endpoint and HTTP method, any investigation identifier or authentication requirements, and the response schema for findings and evidence. Adapt the fetch and response mapping in `results.js` and update the sample data label when the live source is in use.

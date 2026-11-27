# DataTrace AI frontend

From the repository root:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory frontend
```

Open [DataTrace AI](http://127.0.0.1:8000/). The frontend uses browser-native HTML, CSS, and JavaScript with system font fallbacks. There are no package installs or external runtime requests in demo mode.

- **Investigate:** choose a prepared case, enter a problem description, or add report values. Inspect the verdict, simulated steps, comparison, and supporting evidence. Prepared outputs are fictional. Other inputs can produce an out-of-scope or insufficient-evidence result.
- **Evaluation:** run the five fixtures and compare their outputs with the editable answer key. Notes, language, and theme are stored in this browser. Export the visible evaluation data as CSV.
- **About:** review the supported scenarios, investigation stages, and dataset.

`api.js` is the UI's data interface. `mockApi.js` loads prepared data from `sample-findings.json`. When the backend implements the [API contract](./API_CONTRACT.md), set `USE_MOCK = false` in `api.js` and serve the app and API on the same origin. The Python static server runs the mock mode.

For evaluation coordination, see [the team workflow](../tests/evaluation.md).

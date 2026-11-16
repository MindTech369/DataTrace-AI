const form = document.querySelector('#investigation');
const problem = document.querySelector('#problem');
const example = document.querySelector('#example');
const submit = document.querySelector('#submit');
const status = document.querySelector('#status');
const retry = document.querySelector('#retry');
const tableRegion = document.querySelector('#table-region');
const findings = document.querySelector('#findings');
const details = document.querySelector('#details');
const outcome = document.querySelector('#outcome');

let cases;
let submittedProblem;

function normalize(value) {
  return value.trim().replace(/\s+/g, ' ').toLowerCase();
}

function fillList(id, entries, emptyMessage) {
  const list = document.querySelector(id);
  const lines = entries.length ? entries : [emptyMessage];
  list.replaceChildren(...lines.map((line) => {
    const item = document.createElement('li');
    item.textContent = line;
    return item;
  }));
}

function showDetails(finding) {
  document.querySelector('#details-title').textContent = finding.type;
  document.querySelector('#details-record').textContent = finding.record;
  document.querySelector('#details-description').textContent = finding.description;
  renderOutcome(finding);
  details.showModal();
}

function renderOutcome(finding, prefix = '') {
  fillList(`#${prefix}checks`, (finding.checks ?? []).map(({name, result, detail}) =>
    `${name} · ${result}. ${detail}`), 'No checks are available.');
  fillList(`#${prefix}evidence`, (finding.evidence ?? []).map(({source, detail}) =>
    `${source} · ${detail}`), 'No evidence is available.');
  document.querySelector(`#${prefix}explanation`).textContent =
    finding.explanation || 'No explanation is available.';
}

function renderFinding(finding) {
  const row = document.createElement('tr');
  for (const value of [finding.type, finding.record, finding.description]) {
    row.insertCell().textContent = value;
  }
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'View details';
  button.setAttribute('aria-label', `View details for ${finding.record}`);
  button.addEventListener('click', () => showDetails(finding));
  row.insertCell().append(button);
  return row;
}

async function getCases() {
  if (cases) return cases;
  const response = await fetch(new URL('./sample-findings.json', import.meta.url));
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const loadedCases = await response.json();
  if (!cases) {
    for (const item of loadedCases) {
      example.add(new Option(`${item.id} · ${item.label}`, item.id));
    }
    example.disabled = false;
    document.querySelector('#example-help').textContent =
      'Demo mode uses prepared results for the example problems.';
    cases = loadedCases;
  }
  return cases;
}

async function investigate(text) {
  submit.disabled = true;
  retry.hidden = true;
  tableRegion.hidden = true;
  outcome.hidden = true;
  findings.replaceChildren();
  status.textContent = 'Loading investigation…';

  try {
    const availableCases = await getCases();
    const match = availableCases.find((item) => normalize(item.problem) === normalize(text));
    if (!match) {
      status.textContent = 'No demo case matches this problem. Choose an example to see a sample investigation.';
      return;
    }
    findings.append(...match.findings.map(renderFinding));
    tableRegion.hidden = match.findings.length === 0;
    if (match.outcome && match.findings.length === 0) {
      renderOutcome(match.outcome, 'outcome-');
      outcome.hidden = false;
    }
    status.textContent = match.findings.length === 0
      ? 'No discrepancies found for this demo case.'
      : `${match.findings.length} ${match.findings.length === 1 ? 'finding' : 'findings'} · ${match.id}`;
  } catch {
    status.textContent = 'Could not load the investigation.';
    retry.hidden = false;
  } finally {
    submit.disabled = false;
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  if (submit.disabled) return;
  submittedProblem = problem.value.trim();
  if (!submittedProblem) {
    problem.setCustomValidity('Describe the KPI discrepancy.');
    problem.reportValidity();
    return;
  }
  investigate(submittedProblem);
});

retry.addEventListener('click', () => investigate(submittedProblem));
problem.addEventListener('input', () => problem.setCustomValidity(''));
example.addEventListener('change', () => {
  const selected = cases.find((item) => item.id === example.value);
  if (!selected) return;
  problem.value = selected.problem;
  problem.setCustomValidity('');
});
getCases().catch(() => {
  document.querySelector('#example-help').textContent =
    'Examples could not load. Reload the page, or submit a problem to retry.';
});

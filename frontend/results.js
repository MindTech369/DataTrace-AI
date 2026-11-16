const status = document.querySelector('#status');
const retry = document.querySelector('#retry');
const tableRegion = document.querySelector('#table-region');
const findings = document.querySelector('#findings');
const details = document.querySelector('#details');

function showDetails(finding) {
  document.querySelector('#details-title').textContent = finding.type;
  document.querySelector('#details-record').textContent = finding.record;
  document.querySelector('#details-description').textContent = finding.description;
  const evidence = document.querySelector('#evidence');
  const items = (finding.evidence ?? []).map((entry) => {
    const item = document.createElement('li');
    item.textContent = entry;
    return item;
  });
  evidence.replaceChildren(...items);
  evidence.hidden = items.length === 0;
  document.querySelector('#no-evidence').hidden = items.length > 0;
  details.showModal();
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

async function loadFindings() {
  status.textContent = 'Loading findings…';
  retry.hidden = true;
  tableRegion.hidden = true;
  findings.replaceChildren();

  try {
    const response = await fetch(new URL('./sample-findings.json', import.meta.url));
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const results = await response.json();
    findings.append(...results.map(renderFinding));
    tableRegion.hidden = results.length === 0;
    status.textContent = results.length === 0
      ? 'No discrepancies found.'
      : `${results.length} ${results.length === 1 ? 'finding' : 'findings'}`;
  } catch {
    status.textContent = 'Could not load the findings.';
    retry.hidden = false;
  }
}

retry.addEventListener('click', loadFindings);
loadFindings();

import {bar, list, node} from './resultView.js';

const keys = ['id','scenario','input','expected','predicted','correct','checksCorrect','evidenceSupported','insufficientCorrect','notes'];
const scope = ['date_range', 'status_filter', 'duplicates', 'outside_scope'];
function sameIds(a, b) {
  if (a.length !== b.length) return false;
  const expected = [...b].sort();
  return [...a].sort().every((id, index) => id === expected[index]);
}
const ids = (items) => list(items).map((item) => item.id);

function score(test, run) {
  const expected = test.expected ?? {};
  const result = run?.result;
  if (!result) return {};
  return {
    correct: expected.cause_code ? expected.cause_code === result.cause_code && (!expected.status || expected.status === result.status) : null,
    checks: Array.isArray(expected.check_ids) ? sameIds(ids(result.checks), expected.check_ids) : null,
    evidence: expected.status === 'supported'
      ? result.status === 'supported' && Boolean(result.explanation?.trim()) &&
        sameIds(ids(result.evidence), list(expected.evidence_ids)) && list(expected.evidence_ids).length > 0
      : null,
    insufficient: expected.status === 'insufficient_evidence' ? result.status === expected.status : null
  };
}

export function evaluationRows(cases, runs) {
  const byId = new Map(runs.map((run) => [run.test.id, run]));
  return cases.map((test) => {
    const run = byId.get(test.id);
    return {test, run, ...score(test, run)};
  });
}

function stats(rows) {
  const scored = rows.filter((row) => typeof row.correct === 'boolean');
  const correct = scored.filter((row) => row.correct).length;
  return {total: scored.length, correct};
}

function describe(row, t, language) {
  const {test, run} = row;
  const yesNo = (flag) => typeof flag === 'boolean' ? t(flag ? 'yes' : 'no') : flag === null ? t('na') : '—';
  const scenario = test.scenario || 'statusMissing';
  return [
    test.id, t(scenario), test.input?.user_problem || test.input?.kpi || '—',
    (language === 'ar' ? test.expected?.cause_ar : test.expected?.cause) || test.expected?.cause_code || '—',
    run?.result?.most_likely_cause || run?.result?.cause_code || (run?.error ? t('failed') : '—'),
    typeof row.correct === 'boolean' ? `${row.correct ? '✓' : '✕'} ${yesNo(row.correct)}` : yesNo(row.correct),
    yesNo(row.checks), yesNo(row.evidence), yesNo(row.insufficient)
  ];
}

export function renderEvaluation(rows, notes, {t, language, saveNote}) {
  const columns = document.querySelector('#evaluation-columns');
  columns.replaceChildren(...keys.map((key) => {
    const header = node('th', '', t(key));
    header.scope = 'col';
    return header;
  }));
  const body = document.querySelector('#evaluation-rows');
  body.replaceChildren(...rows.map((row) => {
    const tr = node('tr');
    for (const [index, value] of describe(row, t, language).entries()) {
      const cell = node(index === 0 ? 'th' : 'td', '', value);
      if (index === 0) cell.scope = 'row';
      if (index === 5 && typeof row.correct === 'boolean') cell.className = row.correct ? 'positive' : 'negative';
      if (index >= 2 && index <= 4) cell.dir = 'auto';
      tr.append(cell);
    }
    const cell = node('td');
    const input = node('textarea');
    input.rows = 2;
    input.maxLength = 2000;
    input.dir = 'auto';
    input.value = notes[row.test.id] ?? '';
    input.setAttribute('aria-label', `${t('notes')} · ${row.test.id}`);
    input.addEventListener('input', () => saveNote(row.test.id, input.value));
    cell.append(input);
    tr.append(cell);
    return tr;
  }));

  const {correct,total} = stats(rows);
  const insufficient = rows.filter((row) => typeof row.insufficient === 'boolean');
  const percent = (a, b) => b ? new Intl.NumberFormat(language, {style:'percent',maximumFractionDigits:1}).format(a / b) : '—';
  const metric = (label, value) => {
    const tile = node('div', 'surface stat');
    tile.append(node('span', 'muted', t(label)), node('strong', '', value));
    return tile;
  };
  document.querySelector('#evaluation-metrics').replaceChildren(
    metric('accuracy', percent(correct, total)), metric('evaluated', `${total} / ${rows.length}`),
    metric('insufficientHandled', insufficient.length ? `${insufficient.filter((row) => row.insufficient).length} / ${insufficient.length}` : '—')
  );
  const chart = document.querySelector('#chart');
  chart.replaceChildren(...scope.map((scenario) => {
    const group = stats(rows.filter((row) => row.test.scenario === scenario));
    const row = node('div', 'chart-row');
    const label = t(scenario);
    const value = percent(group.correct, group.total);
    row.append(node('span', '', label), bar(group.correct, group.total, `${label} · ${value}`),
      node('strong', '', value));
    return row;
  }));
}

export function exportRows(rows, notes, t, language) {
  // Prefix spreadsheet formulas, including those entered in notes.
  const cell = (value) => {
    const text = String(value ?? '');
    const safe = /^[\s]*[=+\-@]|^[\t\r\n]/.test(text) ? `'${text}` : text;
    return `"${safe.replaceAll('"','""')}"`;
  };
  return '\uFEFF' + [
    keys.map(t),
    ...rows.map((row) => [...describe(row, t, language), notes[row.test.id] ?? ''])
  ].map((row) => row.map(cell).join(',')).join('\r\n');
}

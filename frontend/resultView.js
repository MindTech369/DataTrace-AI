export function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = text;
  return element;
}

export const list = (value) => Array.isArray(value) ? value.filter((item) => item != null) : [];
const statuses = ['supported', 'hypothesis', 'insufficient_evidence', 'out_of_scope'];
const numbers = (language) => new Intl.NumberFormat(language, {maximumFractionDigits: 2});

function action(label, onClick) {
  const button = node('button', '', label);
  button.type = 'button';
  button.addEventListener('click', onClick);
  return button;
}

function panel(title, className = '') {
  const section = node('section', `surface result-panel ${className}`);
  section.append(node('h2', '', title));
  return section;
}

export function bar(value, max, label, className = '') {
  const meter = node('progress', `bar ${className}`);
  meter.max = max || 1;
  meter.value = value;
  meter.setAttribute('aria-label', label);
  return meter;
}

function comparison(data, {t, language}) {
  const section = panel(t('kpiComparison'));
  const a = data?.report_a;
  const b = data?.report_b;
  const format = numbers(language);
  const metrics = node('div', 'comparison');
  for (const [key, value] of [['reportA', a], ['reportB', b]]) {
    const cell = node('div', 'stat');
    const valueLabel = Number.isFinite(value) ? format.format(value) : '—';
    cell.append(node('span', 'muted', t(key)), node('strong', '', valueLabel));
    if (data?.unit && Number.isFinite(value)) cell.append(node('small', 'muted', data.unit));
    if (Number.isFinite(a) && Number.isFinite(b) && a >= 0 && b >= 0) {
      cell.append(bar(value, Math.max(a, b), `${t(key)}: ${valueLabel}`));
    }
    metrics.append(cell);
  }
  const gap = Number.isFinite(a) && Number.isFinite(b) ? Math.abs(a - b) : null;
  const delta = node('div', 'stat');
  delta.append(node('span', 'muted', t('gap')), node('strong', '', gap === null ? '—' : format.format(gap)));
  if (gap !== null && b !== 0) {
    const percent = gap / Math.abs(b) * 100;
    delta.append(node('small', 'muted', `${format.format(percent)}% · ${t('baseline')}`));
  }
  metrics.append(delta);
  section.append(metrics);
  return section;
}

function renderChecks(checks, {t, copy}) {
  const section = panel(t('checks'));
  if (!checks.length) section.append(node('p', 'muted', t('noData')));
  checks.forEach((check, index) => {
    const entry = node('details', 'check');
    entry.id = `result-check-${index + 1}`;
    const summary = node('summary', 'check-summary');
    const text = node('span', 'check-name', check.name || `${t('check')} ${index + 1}`);
    if (check.scenario) text.append(node('small', 'muted', t(check.scenario)));
    const badge = ['pass', 'flagged', 'inconclusive'].includes(check.status) ? check.status : '';
    summary.append(text, node('span', `badge ${badge}`, t(badge || 'statusMissing')));
    entry.append(summary, node('p', '', check.result || t('noData')));
    if (check.query) {
      const pre = node('pre');
      pre.append(node('code', '', check.query));
      entry.append(action(t('copyQuery'), () => copy(check.query)), pre);
    }
    if (check.raw_numbers != null) {
      entry.append(node('h3', '', t('raw')), node('pre', '', JSON.stringify(check.raw_numbers, null, 2)));
    }
    section.append(entry);
  });
  return section;
}

function renderEvidence(evidence, data, {t, language}) {
  const section = panel(t('evidence'));
  const stats = node('div', 'metrics');
  const format = numbers(language);
  for (const item of evidence) {
    const tile = node('div', 'stat');
    const value = typeof item.value === 'number' ? format.format(item.value) : item.value ?? '—';
    tile.append(node('span', 'muted', item.label || t('evidence')), node('strong', '', value));
    if (item.source) tile.append(node('small', 'muted', item.source));
    if (item.detail) tile.append(node('p', '', item.detail));
    stats.append(tile);
  }
  section.append(evidence.length ? stats : node('p', 'muted', t('noData')));
  const a = data?.report_a;
  const b = data?.report_b;
  const gap = Number.isFinite(a) && Number.isFinite(b) ? Math.abs(a - b) : 0;
  const parts = evidence.filter((item) => Number.isFinite(item.gap_contribution) && item.gap_contribution > 0);
  const explained = parts.reduce((sum, item) => sum + item.gap_contribution, 0);
  if (gap && parts.length && explained <= gap) {
    const stack = node('div', 'stack');
    const legend = node('ul', 'legend');
    const slices = explained < gap ? [...parts, {label: t('remaining'), gap_contribution: gap - explained}] : parts;
    slices.forEach((item, index) => {
      const slice = node('span', `slice slice-${index % 3}`);
      slice.style.flexGrow = item.gap_contribution;
      stack.append(slice);
      legend.append(node('li', '', `${item.label || t('evidence')} · ${format.format(item.gap_contribution)}`));
    });
    stack.setAttribute('aria-hidden', 'true');
    section.append(node('h3', '', t('contribution')), stack, legend);
  }
  return section;
}

function renderRules(rules, t) {
  const section = panel(t('rules'));
  if (!rules.length) section.append(node('p', 'muted', t('noData')));
  rules.forEach((rule, index) => {
    const card = node('article', 'rule');
    card.id = `result-rule-${index + 1}`;
    card.tabIndex = -1;
    const heading = node('div', 'section-head');
    heading.append(node('h3', '', `${t('ruleRef')} ${index + 1} · ${rule.document || t('source')}`));
    if (rule.assumption === true) heading.append(node('span', 'badge hypothesis', t('assumption')));
    card.append(heading, node('p', '', rule.snippet || t('noData')));
    section.append(card);
  });
  return section;
}

function renderExplanation(value, checks, rules, {t, copy}) {
  const section = panel(t('explanation'));
  const paragraph = node('p');
  if (!value) paragraph.textContent = t('noData');
  else for (const token of value.split(/(\[(?:Rule|Check) \d+\])/g)) {
    const matches = token.match(/^\[(Rule|Check) (\d+)\]$/);
    const index = Number(matches?.[2]);
    const rule = matches?.[1] === 'Rule';
    if (!matches || index < 1 || index > (rule ? rules.length : checks.length)) {
      paragraph.append(token);
      continue;
    }
    const target = `result-${rule ? 'rule' : 'check'}-${index}`;
    const link = node('a', 'reference', `[${t(rule ? 'ruleRef' : 'checkRef')} ${index}]`);
    link.href = `#${target}`;
    link.addEventListener('click', (event) => {
      event.preventDefault();
      const card = document.getElementById(target);
      if (card instanceof HTMLDetailsElement) card.open = true;
      (card.querySelector('summary') || card).focus();
      card.scrollIntoView({block:'nearest'});
    });
    paragraph.append(link);
  }
  section.append(paragraph);
  if (value) section.append(action(t('copyExplanation'), () => copy(value)));
  return section;
}

export function renderResult(data, helpers) {
  const {t, download, localized, print} = helpers;
  const verdict = panel(t('verdict'), 'verdict');
  const status = statuses.includes(data.status) ? data.status : 'statusMissing';
  verdict.dataset.status = status;
  const cause = localized?.cause || (data.most_likely_cause && t(data.most_likely_cause)) || t(status === 'insufficient_evidence' ? 'insufficientCopy' : 'noCause');
  verdict.append(node('span', `badge ${status}`, t(status)), node('p', 'cause', cause));
  const actions = node('div', 'form-actions result-actions');
  actions.append(action(t('download'), download), action(t('print'), print));
  verdict.append(actions);
  const withTranslation = (items, translations) =>
    list(items).map((item, index) => ({...item, ...translations?.[index]}));
  const checks = withTranslation(data.checks, localized?.checks);
  const rules = withTranslation(data.rules, localized?.rules);
  const evidence = withTranslation(data.evidence, localized?.evidence);
  const values = {...data.kpi_comparison};
  if (localized?.unit) values.unit = localized.unit;
  const extra = [];
  if (data.clarification_message) {
    const clarification = panel(t('moreInfo'), 'clarification');
    clarification.append(node('p', 'report-text', data.clarification_message), node('p', 'muted', t('continueInfo')));
    extra.push(clarification);
  }
  if (data.agent_state) {
    const execution = panel(t('finalReport'));
    if (data.report_source === 'fallback') execution.append(node('p','notice',t('fallback')));
    if (data.api_status) execution.append(node('p','muted', `${t('apiStatus')}: ${t('api_' + data.api_status)}`));
    for (const [key, items] of [['executionErrors', data.execution_errors], ['validationErrors', data.validation_errors], ['missingInfo', data.missing_info]]) {
      if (!list(items).length) continue;
      const box = node('div', key === 'executionErrors' ? 'notice error' : 'notice');
      const entries = node('ul');
      entries.append(...list(items).map((item) => node('li', '', String(item))));
      box.append(node('strong', '', t(key)), entries);
      execution.append(box);
    }
    execution.append(node('p','report-text', data.explanation || t('noData')));
    execution.append(node('p','muted', `${t('evidenceStatus')}: ${t(data.evidence_status || 'statusMissing')}`));
    execution.append(node('p','muted', `${t('attempt')}: ${data.investigation_attempts ?? '—'}`));
    if (data.investigation_stop_reason) execution.append(node('p','muted', `${t('stopReason')}: ${data.investigation_stop_reason}`));
    if (data.report_validation) {
      const validation = node('details');
      validation.append(node('summary','',t('reportValidation')),node('pre','',JSON.stringify(data.report_validation,null,2)));
      execution.append(validation);
    }
    extra.push(execution);
  }
  return [
    ...extra, verdict, comparison(values, helpers), renderChecks(checks, helpers),
    renderEvidence(evidence, values, helpers), renderRules(rules, t),
    ...(!data.agent_state ? [renderExplanation(localized?.explanation || data.explanation, checks, rules, helpers)] : [])
  ];
}

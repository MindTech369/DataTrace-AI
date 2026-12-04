import {USE_MOCK, setDemoMode, getTestCases, runAllTests, runInvestigation, checkHealth, getConfiguration} from './api.js';
import {evaluationRows, exportRows, renderEvaluation} from './evaluation.js';
import {translate} from './i18n.js';
import {list, node, renderResult} from './resultView.js';

const $ = (query) => document.querySelector(query);
const root = document.documentElement;
const form = $('#investigation');
const run = $('#run');
const evaluate = $('#evaluate');
const stepIds = ['scope','understand','retrieve','plan','checks','verify','report'];
const scenarioIds = ['date_range','status_filter','duplicates'];
const routeIds = ['investigate','evaluation','about'];
const icons = {date_range:'◷', status_filter:'≡', duplicates:'▱', outside_scope:'↗'};
const read = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem(`datatrace-${key}`)) ?? fallback; }
  catch { return fallback; }
};
const save = (key, value) => {
  try { localStorage.setItem(`datatrace-${key}`, JSON.stringify(value)); }
  catch { /* The application also works with storage unavailable. */ }
};

let language = read('language', 'en') === 'ar' ? 'ar' : 'en';
let theme = read('theme', 'light') === 'dark' ? 'dark' : 'light';
let cases = [];
let runs = [];
const notes = read('evaluation-notes', {});
let selectedCase;
let lastInput;
let lastResult;
let lastCase;
let messageKey;
let statusKey = 'ready';
let evaluationMessage;
let stepStates = {};
let toastTimer;
let events = [];
const modeDrafts = {};
const requiredFields = ['user_problem','report_a','report_b','data_source'];
const t = (key) => translate(language, key);

function showRoute() {
  const requested = window.location.hash.slice(1);
  if (requested === 'main') return;
  const route = routeIds.includes(requested) ? requested : 'investigate';
  for (const id of routeIds) {
    document.getElementById(id).hidden = id !== route;
    const link = $(`nav a[href="#${id}"]`);
    if (id === route) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}

function showToast(key) {
  const toast = $('#toast');
  toast.textContent = t(key);
  toast.classList.add('visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('visible'), 2600);
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast('copied');
  } catch { showToast('copyError'); }
}

function download(fileName, content, contentType) {
  const url = URL.createObjectURL(new Blob([content], {type:contentType}));
  const link = node('a');
  link.href = url;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function printResult() {
  const closed = [...$('#result').querySelectorAll('details:not([open])')];
  closed.forEach((detail) => { detail.open = true; });
  window.addEventListener('afterprint', () => closed.forEach((detail) => { detail.open = false; }), {once:true});
  window.print();
}

let messageDetail;
const errorKeys = ['requestError','backendUnreachable','serviceUnavailable','validationError','unexpectedResponse','timeout','busy','configuration'];
function showMessage(key, detail) {
  messageKey = key;
  messageDetail = detail;
  const message = $('#form-message');
  message.hidden = !key;
  message.textContent = key ? [t(key), detail].filter(Boolean).join(' ') : '';
  message.classList.toggle('error', errorKeys.includes(key));
}

let healthKey;
let healthDetail;
function renderHealth() {
  const line = $('#backend-health');
  line.hidden = USE_MOCK || !healthKey;
  line.textContent = healthKey ? [t(healthKey), healthDetail].filter(Boolean).join(' ') : '';
  line.classList.toggle('error', healthKey === 'healthDown' || healthKey === 'healthNoKey');
  line.classList.toggle('ok', healthKey === 'healthOk');
}

async function refreshHealth() {
  if (USE_MOCK) { renderHealth(); return; }
  healthKey = 'healthChecking'; healthDetail = undefined; renderHealth();
  try {
    const health = await checkHealth();
    healthKey = health.gemini_key_configured ? 'healthOk' : 'healthNoKey';
    healthDetail = health.url;
  } catch (error) {
    healthKey = 'healthDown';
    healthDetail = error.url || error.detail;
  }
  renderHealth();
}

function setStatus(key) {
  statusKey = key;
  $('#run-status').textContent = t(key);
  run.textContent = t(key === 'running' ? 'running' : 'run');
}

function renderSteps() {
  $('#steps').replaceChildren(...stepIds.map((id, index) => {
    const state = stepStates[id] ?? 'pending';
    const step = node('li', `step ${state}`);
    if (state === 'running') step.setAttribute('aria-current', 'step');
    const marker = node('span', 'step-marker', state === 'done' ? '✓' : state === 'failed' ? '!' : String(index + 1));
    marker.setAttribute('aria-hidden', 'true');
    const name = node('span', 'step-name', t(`${id}Step`));
    name.append(node('small', '', t(state)));
    step.append(marker, name);
    return step;
  }));
}

function renderEvents() {
  $('#event-log').replaceChildren(...events.map((event) => node('li','',
    `${t(event.id + 'Step')} · ${t(event.status)} · ${t('attempt')} ${event.attempt} / ${event.max_attempts}`)));
}

function renderExamples() {
  $('#examples').replaceChildren();
  $('#extra-examples').replaceChildren();
  if (!USE_MOCK) return;
  for (const [index, item] of cases.entries()) {
    const compact = index >= 3;
    const label = language === 'ar' ? item.ar?.title || item.title : item.title;
    const description = language === 'ar' ? item.ar?.description || item.description : item.description;
    const button = node('button', compact ? 'extra-case' : 'example');
    button.type = 'button';
    button.disabled = run.disabled;
    button.setAttribute('aria-pressed', String(selectedCase === item.id));
    const symbol = node('span', 'case-icon', icons[item.scenario] || '·');
    symbol.setAttribute('aria-hidden','true');
    const copy = node('span');
    copy.append(node('strong','',label));
    if (!compact) copy.append(node('small','muted',description));
    button.append(symbol, copy);
    button.addEventListener('click', () => {
      selectedCase = item.id;
      for (const key of requiredFields) form.elements[key].value = item.input[key] ?? '';
      validateFields(item.input, false);
      showMessage();
      for (const card of form.querySelectorAll('[aria-pressed]')) {
        card.setAttribute('aria-pressed', String(card === button));
      }
    });
    $(compact ? '#extra-examples' : '#examples').append(button);
  }
}

function renderOutput() {
  const target = $('#result');
  const limitations = $('#limitations');
  const localized = language === 'ar' ? lastCase?.ar : undefined;
  if (!lastResult) {
    const card = node('section', 'surface empty');
    const motif = node('div', 'empty-icon', '⌕');
    motif.setAttribute('aria-hidden', 'true');
    card.append(motif, node('h2', '', t('emptyTitle')), node('p', 'muted', t('emptyCopy')));
    target.replaceChildren(card);
  } else {
    target.replaceChildren(...renderResult(lastResult, {
      t, language, localized, copy, print: printResult,
      download: () => download('datatrace-investigation.json', JSON.stringify(lastResult, null, 2), 'application/json')
    }));
  }
  limitations.replaceChildren();
  const reported = list(localized?.limitations ?? lastResult?.limitations);
  if (reported.length) {
    const items = node('ul');
    items.append(...reported.map((line) => node('li', '', line)));
    limitations.append(items);
  } else limitations.append(node('p', 'muted', t(lastResult ? 'missingLimit' : USE_MOCK ? 'demoLimit' : 'initialLimit')));
}

function readInput() {
  return Object.fromEntries(requiredFields.map((key) => [key, form.elements[key].value.trim()]));
}

function validateFields(input, show = true, serverFields = {}) {
  let valid = true;
  for (const key of requiredFields) {
    const invalid = Boolean(serverFields[key]) || typeof input[key] !== 'string' || !input[key].trim();
    const field = form.elements[key];
    const error = document.getElementById('error-' + key);
    field.setAttribute('aria-invalid', String(show && invalid));
    error.hidden = !show || !invalid;
    error.textContent = invalid ? t('requiredText') : '';
    valid &&= !invalid;
  }
  return valid;
}

async function investigate(input) {
  if (run.disabled) return;
  run.disabled = true;
  $('#demo-toggle').disabled = true;
  $('#retry').hidden = true;
  renderExamples();
  lastInput = input;
  lastResult = undefined;
  lastCase = undefined;
  stepStates = {};
  events = [];
  renderEvents();
  showMessage();
  setStatus('running');
  renderSteps();
  renderOutput();
  $('#result').setAttribute('aria-busy', 'true');
  try {
    const data = await runInvestigation(input, {onStep(id, status, event) {
      if (event) { events.push(event); renderEvents(); }
      stepStates[id] = status;
      renderSteps();
    }});
    lastResult = data;
    if (USE_MOCK) {
      lastCase = cases.find((item) =>
        item.input.user_problem === input.user_problem && item.result.cause_code === data.cause_code);
    }
    stepStates = Object.fromEntries(list(data.steps)
      .filter((step) => stepIds.includes(step.id) && ['done','failed','skipped'].includes(step.status))
      .map((step) => [step.id, step.status]));
    for (const id of stepIds) stepStates[id] ??= 'skipped';
    if (data.status === 'out_of_scope') showMessage('scopeMessage');
    if (data.execution_status === 'failed') {
      showMessage('agentFailed', list(data.execution_errors).join(' '));
      $('#retry').hidden = false;
    }
    setStatus(data.execution_status === 'failed' ? 'failed' : 'completed');
  } catch (error) {
    if (error.fields) validateFields(input, true, error.fields);
    stepStates = Object.fromEntries(stepIds.map((id) => [id, stepStates[id] === 'running' ? 'failed' : stepStates[id] || 'skipped']));
    setStatus('failed');
    const code = error.code || error.message;
    showMessage(errorKeys.includes(code) || code === 'dependencies_unavailable' ? code : 'requestError', error.url || error.detail);
    if (code === 'backendUnreachable') refreshHealth();
    $('#retry').hidden = false;
  } finally {
    run.disabled = false;
    $('#demo-toggle').disabled = false;
    renderExamples();
    renderSteps();
    renderOutput();
    $('#result').removeAttribute('aria-busy');
  }
}

function repaintEvaluation() {
  renderEvaluation(evaluationRows(cases, runs), notes, {t, language, saveNote(id, value) {
    notes[id] = value;
    save('evaluation-notes', notes);
  }});
}

function applySettings() {
  root.lang = language;
  root.dir = language === 'ar' ? 'rtl' : 'ltr';
  root.dataset.theme = theme;
  $('#language').textContent = language === 'ar' ? 'EN' : 'العربية';
  $('#language').lang = language === 'ar' ? 'en' : 'ar';
  $('#theme').setAttribute('aria-label', t('dark'));
  $('#theme').setAttribute('aria-pressed', String(theme === 'dark'));
  for (const element of document.querySelectorAll('[data-t]')) element.textContent = t(element.dataset.t);
  for (const element of document.querySelectorAll('[data-aria]')) element.setAttribute('aria-label', t(element.dataset.aria));
  for (const element of document.querySelectorAll('[data-placeholder]')) element.placeholder = t(element.dataset.placeholder);
  $('#about-scope').replaceChildren(...scenarioIds.map((id) => node('li','',t(id))));
  $('#about-steps').replaceChildren(...stepIds.map((id) => node('li','',t(`${id}Step`))));
  if (evaluationMessage) $('#evaluation-status').textContent = t(evaluationMessage);
  showMessage(messageKey, messageDetail);
  renderHealth();
  setStatus(statusKey);
  renderExamples();
  renderSteps();
  renderEvents();
  renderOutput();
  repaintEvaluation();
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const input = readInput();
  if (!validateFields(input)) {
    showMessage('inputNeeded');
    form.querySelector('[aria-invalid="true"]').focus();
    return;
  }
  investigate(input);
});
form.addEventListener('input', () => {
  validateFields(readInput());
  if (selectedCase) {
    selectedCase = undefined;
    renderExamples();
  }
  if (messageKey === 'inputNeeded') showMessage();
});
$('#retry').addEventListener('click', () => investigate(lastInput));
$('#language').addEventListener('click', () => {
  language = language === 'ar' ? 'en' : 'ar';
  save('language', language);
  applySettings();
});
$('#theme').addEventListener('click', () => {
  theme = theme === 'dark' ? 'light' : 'dark';
  save('theme', theme);
  root.dataset.theme = theme;
  $('#theme').setAttribute('aria-pressed', String(theme === 'dark'));
});
evaluate.addEventListener('click', async () => {
  evaluate.disabled = true;
  $('#demo-toggle').disabled = true;
  $('#evaluation-progress').hidden = false;
  const progress = $('#progress');
  progress.max = cases.length || 1;
  progress.value = 0;
  evaluationMessage = 'running';
  $('#evaluation-status').textContent = t(evaluationMessage);
  runs = [];
  repaintEvaluation();
  try {
    runs = await runAllTests({onProgress(completed, total) {
      progress.max = total || 1;
      progress.value = completed;
      $('#evaluation-status').textContent = `${t('running')} ${completed} / ${total}`;
    }});
    evaluationMessage = runs.some((item) => item.error) ? 'testError' : 'completed';
  } catch { evaluationMessage = 'testError'; }
  finally {
    $('#evaluation-status').textContent = t(evaluationMessage);
    evaluate.disabled = false;
    $('#demo-toggle').disabled = false;
    repaintEvaluation();
  }
});
$('#csv').addEventListener('click', () => download('datatrace-evaluation.csv',
  exportRows(evaluationRows(cases, runs), notes, t, language), 'text/csv;charset=utf-8'));
window.addEventListener('hashchange', showRoute);

function updateMode() {
  $('#mode').dataset.t = USE_MOCK ? 'demo' : 'live';
  $('#mode').classList.toggle('demo', USE_MOCK);
  $('#demo-toggle').checked = USE_MOCK;
  $('#evaluation-intro').dataset.t = USE_MOCK ? 'evaluationCopy' : 'demoEvaluationOnly';
  form.querySelector('[data-t="choose"], [data-t="liveInputHelp"]').dataset.t = USE_MOCK ? 'choose' : 'liveInputHelp';
  evaluate.disabled = !USE_MOCK;
  lastResult = undefined;
  lastCase = undefined;
  selectedCase = undefined;
  runs = [];
  events = [];
  stepStates = {};
  setStatus('ready');
  showMessage();
  $('#retry').hidden = true;
  applySettings();
  refreshHealth();
}
$('#demo-toggle').addEventListener('change', () => {
  modeDrafts[USE_MOCK ? 'demo' : 'live'] = readInput();
  setDemoMode($('#demo-toggle').checked);
  const draft = modeDrafts[USE_MOCK ? 'demo' : 'live'] || {};
  for (const key of requiredFields) form.elements[key].value = draft[key] || '';
  validateFields(draft, false);
  updateMode();
});
updateMode();
// config.json `demo_mode: true` starts in Demo mode (prepared mock data).
getConfiguration().then((config) => {
  if (config.demo_mode === true && !USE_MOCK) {
    setDemoMode(true);
    updateMode();
  }
}).catch(() => {});

showRoute();
applySettings();
getTestCases().then((prepared) => {
  cases = prepared;
  renderExamples();
  repaintEvaluation();
}).catch(() => {
  if (USE_MOCK) $('#examples-error').hidden = false;
  $('#evaluation-progress').hidden = false;
  evaluationMessage = 'testError';
  $('#evaluation-status').textContent = t(evaluationMessage);
});

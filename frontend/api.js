import {loadCases, mockInvestigation} from './mockApi.js';
import {adaptAgentState} from './agentAdapter.js';

export let USE_MOCK = false;
export function setDemoMode(enabled) { USE_MOCK = Boolean(enabled); }
export const getTestCases = loadCases;
let configuration;
const DEFAULT_BASE_URL = 'http://127.0.0.1:8000';

export async function getConfiguration() {
  configuration ??= fetch(new URL('./config.json', import.meta.url), {signal:AbortSignal.timeout(10000)})
    .then((response) => {
      if (!response.ok) throw new Error('configuration');
      return response.json();
    }).catch(() => { configuration = undefined; throw new Error('configuration'); });
  return configuration;
}

// `api_base_url` undefined -> local backend dev URL; "" -> same origin.
export const baseUrl = (config) => (config.api_base_url ?? DEFAULT_BASE_URL).replace(/\/$/,'');

const coded = (code, extra = {}) => Object.assign(new Error(code), {code}, extra);

// FastAPI errors: {"detail": "text"} or, for 422, {"detail": [{"loc": ["body", field], "msg": ...}]}.
async function httpError(response) {
  const body = await response.json().catch(() => ({}));
  if (body.error) return coded(body.error, {fields:body.fields});
  const detail = body.detail;
  if (response.status === 422) {
    const fields = {};
    for (const item of Array.isArray(detail) ? detail : []) {
      const field = Array.isArray(item?.loc) ? item.loc[item.loc.length - 1] : undefined;
      if (typeof field === 'string') fields[field] = item.msg || 'invalid';
    }
    return coded('validationError', {fields});
  }
  if (response.status === 503) return coded('serviceUnavailable', {detail:typeof detail === 'string' ? detail : undefined});
  if (response.status === 409) return coded('busy');
  return coded('requestError', {detail:typeof detail === 'string' ? detail : undefined});
}

// GET /health. Throws code 'backendUnreachable' when no server answers.
export async function checkHealth() {
  const config = await getConfiguration();
  const url = baseUrl(config);
  let response;
  try { response = await fetch(`${url}/health`, {signal:AbortSignal.timeout(5000)}); }
  catch { throw coded('backendUnreachable', {url}); }
  if (!response.ok) throw await httpError(response);
  return {...await response.json(), url};
}

export async function runInvestigation(input, options = {}) {
  if (USE_MOCK) return mockInvestigation(input, options);
  const config = await getConfiguration();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), config.timeout_ms || 300000);
  try {
    let response;
    try {
      response = await fetch(`${baseUrl(config)}/api/investigate`, {
        method:'POST', headers:{'Content-Type':'application/json',Accept:'application/json, application/x-ndjson'},
        body:JSON.stringify(input), signal:controller.signal
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw coded('backendUnreachable', {url:baseUrl(config)});
    }
    if (!response.ok) throw await httpError(response);
    const contentType = response.headers.get('Content-Type') || '';
    if (contentType.includes('application/json')) {
      const payload = await response.json();
      const state = payload?.state ?? payload;
      if (!state || typeof state !== 'object' || Array.isArray(state)) throw new Error('unexpectedResponse');
      return adaptAgentState(state);
    }
    if (!contentType.includes('application/x-ndjson')) throw new Error('unexpectedResponse');
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let result;
    const events = [];
    const consume = (line) => {
      if (!line.trim()) return;
      const message = JSON.parse(line);
      if (message.type === 'step') {
        events.push(message);
        options.onStep?.(message.id, message.status, message);
      } else if (message.type === 'result' && message.state && typeof message.state === 'object' && !Array.isArray(message.state)) {
        result = adaptAgentState(message.state, events);
      } else throw new Error('unexpectedResponse');
    };
    while (true) {
      const {done,value} = await reader.read();
      if (done) break;
      buffer += decoder.decode(value,{stream:true});
      const lines = buffer.split('\n');
      buffer = lines.pop();
      lines.forEach(consume);
    }
    buffer += decoder.decode();
    consume(buffer);
    if (!result) throw new Error('unexpectedResponse');
    return result;
  } catch (error) {
    if (error instanceof SyntaxError) throw new Error('unexpectedResponse');
    if (error.name === 'AbortError') {
      const timeoutError = new Error('timeout');
      timeoutError.code = 'timeout';
      throw timeoutError;
    }
    throw error;
  } finally { clearTimeout(timeout); }
}

export async function runAllTests({onProgress} = {}) {
  if (!USE_MOCK) throw new Error('demoEvaluationOnly');
  const cases = await getTestCases();
  const runs = [];
  for (const test of cases) {
    try {
      const result = await runInvestigation(test.input,{simulate:false});
      runs.push({test,result});
    } catch (error) { runs.push({test,error:error.message}); }
    onProgress?.(runs.length,cases.length);
  }
  return runs;
}

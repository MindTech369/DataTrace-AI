import {loadCases, mockInvestigation} from './mockApi.js';
import {adaptAgentState} from './agentAdapter.js';

export let USE_MOCK = false;
export function setDemoMode(enabled) { USE_MOCK = Boolean(enabled); }
export const getTestCases = loadCases;
let configuration;

async function getConfiguration() {
  configuration ??= fetch(new URL('./config.json', import.meta.url), {signal:AbortSignal.timeout(10000)})
    .then((response) => {
      if (!response.ok) throw new Error('configuration');
      return response.json();
    }).catch(() => { configuration = undefined; throw new Error('configuration'); });
  return configuration;
}

export async function runInvestigation(input, options = {}) {
  if (USE_MOCK) return mockInvestigation(input, options);
  const config = await getConfiguration();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), config.timeout_ms || 300000);
  try {
    const response = await fetch(`${(config.api_base_url || '').replace(/\/$/,'')}/api/investigate`, {
      method:'POST', headers:{'Content-Type':'application/json',Accept:'application/x-ndjson'},
      body:JSON.stringify(input), signal:controller.signal
    });
    if (!response.ok) {
      const body = await response.json().catch(()=>({}));
      const error = new Error(body.error || 'requestError');
      error.fields = body.fields;
      error.code = body.error || 'requestError';
      throw error;
    }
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

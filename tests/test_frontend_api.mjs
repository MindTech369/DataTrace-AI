// Transport simulations. No live model or backend is used by this test.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';

const fixtures = JSON.parse(await fs.readFile(new URL('../frontend/sample-findings.json', import.meta.url), 'utf8'));
let mode = 'normal';
globalThis.fetch = async (url, options) => {
  if (url instanceof URL && url.pathname.endsWith('/config.json')) {
    return new Response(JSON.stringify({api_base_url:'http://test', timeout_ms:15}));
  }
  if (url instanceof URL && url.pathname.endsWith('/sample-findings.json')) {
    return new Response(JSON.stringify(fixtures));
  }
  if (mode === 'offline') throw new TypeError('Network error');
  if (mode === 'timeout') {
    return new Promise((resolve, reject) => {
      options.signal.addEventListener('abort', () => reject(new DOMException('Timeout', 'AbortError')));
    });
  }
  if (mode === 'unexpected') return new Response('HTML error', {headers:{'Content-Type':'text/html'}});
  if (mode === 'json') return new Response(JSON.stringify({
    clarification_message:'Supply report filters', missing_info:['report_b.status'], execution_status:'completed'
  }), {headers:{'Content-Type':'application/json'}});
  if (mode === 'validation') {
    return new Response(JSON.stringify({error:'validation', fields:{data_source:'required'}}), {status:422});
  }
  const event = {type:'step', id:'checks', status:'done', attempt:2, max_attempts:3};
  if (mode === 'truncated') {
    return new Response(JSON.stringify(event) + '\n', {headers:{'Content-Type':'application/x-ndjson'}});
  }
  const state = {
    final_response:'Contract fixture', report_source:'fallback', evidence_status:'sufficient', report_settings:null,
    tool_results:[
      null,
      {tool:'failed', error:'failure', result:{difference:100}},
      {tool:'ok', result:{difference:42}}
    ],
    clarification_message:'Supply status', investigation_attempts:2
  };
  return new Response(JSON.stringify(event) + '\n' + JSON.stringify({type:'result', state}), {
    headers:{'Content-Type':'application/x-ndjson'}
  });
};

const api = await import('../frontend/api.js');
const {evaluationRows} = await import('../frontend/evaluation.js');
assert.equal(api.USE_MOCK, false);
const events = [];
const result = await api.runInvestigation(fixtures[0].input, {onStep:(...event) => events.push(event)});
assert.equal(result.status, 'insufficient_evidence');
assert.equal(result.evidence.length, 1);
assert.equal(result.evidence[0].value, 42);
assert.equal(result.clarification_message, 'Supply status');
assert.equal(events.length, 1);
mode = 'json';
const clarification = await api.runInvestigation(fixtures[0].input);
assert.equal(clarification.clarification_message, 'Supply report filters');
assert.equal(clarification.status, 'statusMissing');
assert.deepEqual(clarification.steps, []);

for (const failure of ['offline','timeout','unexpected','validation','truncated']) {
  mode = failure;
  let caught;
  try { await api.runInvestigation(fixtures[0].input); }
  catch (error) { caught = error; }
  assert.ok(caught, failure);
  if (failure === 'timeout') assert.equal(caught.code, 'timeout');
  if (failure === 'validation') assert.ok(caught.fields.data_source);
}
api.setDemoMode(true);
const runs = await api.runAllTests();
assert.equal(runs.length, 5);
assert.ok(evaluationRows(fixtures, runs).every((row) => row.correct));
console.log('PASS: stream adapter, fallback, clarification, failed-check filtering, transport errors and five demo cases.');

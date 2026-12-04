// Transport simulations. No live model or backend is used by this test.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';

const fixtures = JSON.parse(await fs.readFile(new URL('../frontend/sample-findings.json', import.meta.url), 'utf8'));
let mode = 'normal';
// Shapes produced by backend/main.py (FastAPI) for POST /api/investigate.
const envelope = (extra) => ({mode:'agent', status:'answered', answer:'Report text', execution_status:'completed',
  execution_errors:[], evidence_status:'sufficient', missing_info:[], validation_errors:[], report_validation:{valid:true},
  report_source:'model', rules_used:['kpi_definition.md::section_1'], selected_tools:['verify_discrepancy','retrieve_rules'],
  investigation_attempts:1, investigation_stop_reason:'sufficient', most_likely_cause:'status_filter', tool_results:[
    {tool:'verify_discrepancy', args:{a_reported_count:7269,b_reported_count:7069},
     result:{status:'verified', finding_code:'status_filter', facts:{report_a_count:7269,report_b_count:7069,difference:200}}},
    {tool:'retrieve_rules', args:{}, result:[{chunk_id:'kpi_definition.md::section_1', text:'Delivered Order Count rule'}]},
    {tool:'check_status_filter', args:{}, result:{status:'conflicting_evidence', all_orders:5}},
    {tool:'check_status_filter', args:{status:'shipped'}, result:{all_orders:7269, filtered_orders:74, difference:7195}}
  ], ...extra});
const backend = {
  backendAnswered:[200, envelope()],
  backendNotVerified:[200, envelope({status:'report_not_verified', answer:'Only computed results are shown.', most_likely_cause:null})],
  backendLeak:[200, envelope({status:'more_checks_needed', most_likely_cause:'status_filter'})],
  backendNeeds:[200, envelope({status:'needs_context', answer:'Which status does Report B use?', missing_info:['report_b.status'], tool_results:[], most_likely_cause:null})],
  backendFailed:[200, envelope({status:'failed', execution_status:'failed', execution_errors:['Agent unavailable'], tool_results:[], most_likely_cause:null})],
  backend422:[422, {detail:[{loc:['body','report_a'], msg:'String should have at most 4000 characters'}]}],
  backend503:[503, {detail:'Gemini API key is not configured on the server'}]
};
globalThis.fetch = async (url, options) => {
  if (url instanceof URL && url.pathname.endsWith('/config.json')) {
    return new Response(JSON.stringify({api_base_url:'http://test', timeout_ms:15}));
  }
  if (url instanceof URL && url.pathname.endsWith('/sample-findings.json')) {
    return new Response(JSON.stringify(fixtures));
  }
  if (mode === 'offline') throw new TypeError('Network error');
  if (url === 'http://test/health') {
    return new Response(JSON.stringify({status:'ok',database:'read_only_available',gemini_key_configured:false,agent_live_verified:false}));
  }
  if (mode in backend) {
    const [status, body] = backend[mode];
    return new Response(JSON.stringify(body), {status, headers:{'Content-Type':'application/json'}});
  }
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
mode = 'backendAnswered';
const answered = await api.runInvestigation(fixtures[0].input);
assert.equal(answered.status, 'supported');
assert.equal(answered.most_likely_cause, 'status_filter');
assert.deepEqual(answered.kpi_comparison, {report_a:7269, report_b:7069});
assert.equal(answered.explanation, 'Report text');
assert.equal(answered.rules[0].snippet, 'Delivered Order Count rule');
assert.equal(answered.checks[2].status, 'inconclusive');
assert.ok(answered.evidence.some((item) => item.label === 'difference' && item.value === 200));
assert.ok(!answered.evidence.some((item) => item.label === 'all_orders' && item.value === 5));
assert.ok(answered.evidence.some((item) => item.label === 'all_orders - filtered_orders' && item.value === 7195));
assert.ok(!answered.evidence.some((item) => item.label === 'difference' && item.value === 7195));
for (const [name, expected] of [['backendNotVerified','insufficient_evidence'], ['backendLeak','insufficient_evidence']]) {
  mode = name;
  const outcome = await api.runInvestigation(fixtures[0].input);
  assert.equal(outcome.status, expected, name);
  assert.equal(outcome.most_likely_cause, undefined, name);
}
mode = 'backendNeeds';
const needs = await api.runInvestigation(fixtures[0].input);
assert.equal(needs.clarification_message, 'Which status does Report B use?');
assert.equal(needs.most_likely_cause, undefined);
mode = 'backendFailed';
const failedRun = await api.runInvestigation(fixtures[0].input);
assert.equal(failedRun.execution_status, 'failed');
assert.deepEqual(failedRun.execution_errors, ['Agent unavailable']);
for (const [name, code] of [['backend422','validationError'], ['backend503','serviceUnavailable'], ['offline','backendUnreachable']]) {
  mode = name;
  let caught;
  try { await api.runInvestigation(fixtures[0].input); } catch (error) { caught = error; }
  assert.equal(caught?.code, code, name);
  if (name === 'backend422') assert.ok(caught.fields.report_a);
  if (name === 'backend503') assert.match(caught.detail, /Gemini/);
}
mode = 'normal';
const health = await api.checkHealth();
assert.equal(health.gemini_key_configured, false);
mode = 'offline';
await assert.rejects(api.checkHealth(), (error) => error.code === 'backendUnreachable');
api.setDemoMode(true);
const runs = await api.runAllTests();
assert.equal(runs.length, 5);
assert.ok(evaluationRows(fixtures, runs).every((row) => row.correct));
console.log('PASS: backend envelope mapping, FastAPI errors, health check, stream adapter, fallback, clarification, failed-check filtering, transport errors and five demo cases.');

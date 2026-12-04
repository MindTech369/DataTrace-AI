// Map the current AgentState contract to the existing presentation components.
const object = (value) => value && typeof value === 'object' && !Array.isArray(value) ? value : {};
const array = (value) => Array.isArray(value) ? value.filter(Boolean) : [];
const rejected = new Set(['needs_context','conflicting_evidence','unsupported_comparison','missing_or_changed_reference','invalid_input']);

// backend/main.py (POST /api/investigate) returns a sanitized envelope with
// mode "agent" and an application `status`. Only `answered` confirms a cause.
const backendVerdict = {
  answered:'supported', more_checks_needed:'insufficient_evidence',
  insufficient_evidence:'insufficient_evidence', report_not_verified:'insufficient_evidence'
};
const integer = (value) => Number.isInteger(value) ? value : undefined;

function reportedCounts(tools) {
  for (const item of tools) {
    if (item.tool !== 'verify_discrepancy') continue;
    const facts = object(object(item.result).facts);
    const a = integer(facts.report_a_count), b = integer(facts.report_b_count);
    if (a !== undefined && b !== undefined) return {report_a:a, report_b:b};
  }
  for (const item of tools) {
    const args = object(item.args);
    const a = integer(args.a_reported_count), b = integer(args.b_reported_count);
    if (a !== undefined && b !== undefined) return {report_a:a, report_b:b};
  }
  return {};
}

export function adaptBackendResponse(response) {
  const tools = array(response.tool_results);
  const checks = tools.map((item, index) => {
    const list = Array.isArray(item.result);
    const result = object(item.result);
    const failed = !list && rejected.has(result.status);
    return {
      id:`tool-${index}`, name:item.tool, status: failed ? 'inconclusive' : 'pass',
      result: list ? `${item.result.length} reference(s)` : [result.status, result.finding_code].filter(Boolean).join(' · '),
      raw_numbers:{arguments:item.args, result:item.result}
    };
  });
  const references = new Map();
  for (const item of tools) {
    const refs = Array.isArray(item.result) ? item.result : array(object(item.result).references);
    for (const ref of refs) if (ref?.chunk_id) references.set(ref.chunk_id, {document:ref.chunk_id, snippet:ref.text});
  }
  for (const id of array(response.rules_used)) if (!references.has(id)) references.set(id, {document:id});
  const evidence = [];
  for (const item of tools) {
    if (Array.isArray(item.result)) continue;
    const result = object(item.result);
    if (rejected.has(result.status)) continue;
    for (const [label, value] of Object.entries(object(result.facts || result))) {
      if (typeof value !== 'number' || !Number.isFinite(value)) continue;
      // check_status_filter's `difference` is all_orders - filtered_orders, not the
      // A-vs-B discrepancy (see backend/BACKEND_API). Label it so it is not misread.
      const shown = item.tool === 'check_status_filter' && label === 'difference' ? 'all_orders - filtered_orders' : label;
      evidence.push({label:shown, value, source:item.tool});
    }
  }
  const failed = response.status === 'failed' || response.execution_status === 'failed';
  const clarify = response.status === 'needs_context';
  return {
    status: failed || clarify ? 'statusMissing' : backendVerdict[response.status] || 'statusMissing',
    api_status: response.status,
    most_likely_cause: response.status === 'answered' ? response.most_likely_cause || undefined : undefined,
    kpi_comparison: reportedCounts(tools),
    checks, evidence, rules:[...references.values()],
    explanation: typeof response.answer === 'string' ? response.answer : '',
    limitations: [],
    steps: [],
    clarification_message: clarify ? response.answer : undefined,
    missing_info: array(response.missing_info),
    validation_errors: array(response.validation_errors),
    execution_errors: array(response.execution_errors),
    report_source: response.report_source, report_validation: response.report_validation,
    evidence_status: response.evidence_status, investigation_attempts: response.investigation_attempts,
    investigation_stop_reason: response.investigation_stop_reason,
    execution_status: failed ? 'failed' : response.execution_status,
    agent_state: response
  };
}

export function adaptAgentState(state, events = []) {
  if (state.mode === 'agent') return adaptBackendResponse(state);
  const tools = array(state.tool_results);
  const settings = object(state.report_settings);
  const fallback = state.report_source === 'fallback';
  const sufficient = state.evidence_status === 'sufficient' && !fallback &&
    state.execution_status !== 'failed' && state.report_validation?.valid !== false;
  const checks = tools.map((item, index) => {
    const result = object(item.result);
    const failed = Boolean(item.error || result.error || rejected.has(result.status));
    return {
      id: `tool-${index}`, name: item.tool, status: failed ? 'inconclusive' : 'pass',
      result: result.reason || (failed ? 'Check did not return usable evidence.' : result.status || ''),
      raw_numbers: {arguments: item.args, result: item.result}
    };
  });
  const references = new Map();
  for (const item of tools) {
    for (const reference of array(object(item.result).references)) {
      references.set(reference.chunk_id, {document:reference.chunk_id, snippet:reference.text});
    }
  }
  for (const part of (state.rag_context || '').split(/\n\n(?=\[)/)) {
    const match = part.match(/^\[([^\]]+)\]\n([\s\S]*)$/);
    if (match) references.set(match[1], {document:match[1],snippet:match[2]});
  }
  const evidence = [];
  for (const item of tools) {
    const result = object(item.result);
    if (item.error || result.error || rejected.has(result.status)) continue;
    for (const [label,value] of Object.entries(object(result.facts || result))) {
      if (typeof value === 'number' && Number.isFinite(value)) {
        evidence.push({label,value,source:item.tool});
      }
    }
  }
  const report = typeof state.final_response === 'string' ? state.final_response : '';
  const limitation = report.match(/##\s*Limitations\s*\n([\s\S]*)/i)?.[1];
  const cause = sufficient ? state.most_likely_cause : undefined;
  return {
    status: sufficient ? 'supported' : state.evidence_status ? 'insufficient_evidence' : 'statusMissing',
    most_likely_cause: cause,
    kpi_comparison: {report_a:object(settings.report_a).value,report_b:object(settings.report_b).value},
    checks, evidence, rules:[...references.values()], explanation:report,
    limitations: limitation ? [limitation] : [],
    steps: events.map(({id,status})=>({id,status})),
    clarification_message: state.clarification_message,
    missing_info: array(state.missing_info),
    report_source:state.report_source, report_validation:state.report_validation,
    evidence_status:state.evidence_status, investigation_attempts:state.investigation_attempts,
    investigation_stop_reason:state.investigation_stop_reason,
    execution_status:state.execution_status, has_execution_errors:state.has_execution_errors,
    agent_state:Object.fromEntries([
      'validation_status','validation_errors','identified_kpi','missing_info','tool_results',
      'evidence_status','most_likely_cause','rules_used','rag_context','investigation_attempts',
      'investigation_stop_reason','final_response','report_source','report_validation',
      'clarification_message','execution_status'
    ].filter((key) => key in state).map((key) => [key,state[key]]))
  };
}

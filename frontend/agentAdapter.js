// Map the current AgentState contract to the existing presentation components.
const object = (value) => value && typeof value === 'object' && !Array.isArray(value) ? value : {};
const array = (value) => Array.isArray(value) ? value.filter(Boolean) : [];
const rejected = new Set(['needs_context','conflicting_evidence','unsupported_comparison','missing_or_changed_reference','invalid_input']);

export function adaptAgentState(state, events = []) {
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

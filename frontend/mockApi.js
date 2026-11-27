let fixtures;
const stepIds = ['scope', 'retrieve', 'plan', 'checks', 'verify'];
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const normalize = (text) => (text ?? '').trim().replace(/\s+/g, ' ').toLowerCase();

export function loadCases() {
  fixtures ??= fetch(new URL('./sample-findings.json', import.meta.url))
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    }).catch((error) => {
      fixtures = undefined;
      throw error;
    });
  return fixtures;
}

function findScenario(input) {
  const text = [input.problem, input.date_range, input.filters].filter(Boolean).join(' ');
  if (/forecast|predict|توقع|تنبؤ/i.test(text)) return 'outside_scope';
  if (/duplicat|join|repeated|distinct|تكرار|مكرر/i.test(text)) return 'duplicates';
  if (/status|deliver|cancel|exclu|filter|حالة|تصفية|استبعاد/i.test(text)) return 'status_filter';
  if (/date|month|cutoff|window|september|تاريخ|شهر|فترة/i.test(text)) return 'date_range';
  return input.date_range ? 'date_range' : input.filters ? 'status_filter' : undefined;
}

function unpreparedResult(input) {
  const scenario = findScenario(input);
  if (scenario === 'outside_scope') {
    return {status:'out_of_scope', scenario, steps:[{id:'scope',status:'failed'}]};
  }
  return {
    status: 'insufficient_evidence', scenario,
    steps: [{id:'scope',status:'done'},{id:'verify',status:'done'}],
    kpi_comparison: {report_a: input.report_a, report_b: input.report_b}
  };
}

export async function mockInvestigation(input, {onStep, simulate = true} = {}) {
  const cases = await loadCases();
  const problem = normalize(input.problem);
  const match = cases.find(({input: prepared}) => problem && problem === normalize(prepared.problem) &&
    Object.entries(input).every(([key, value]) => key === 'problem' || prepared[key] === value));
  const result = structuredClone(match?.result ?? unpreparedResult(input));
  const steps = result.steps ?? stepIds.map((id) => ({id,status:'done'}));
  if (simulate) {
    for (const step of steps) {
      onStep?.(step.id, 'running');
      await delay(175);
      onStep?.(step.id, step.status);
    }
  }
  return {...result, steps};
}

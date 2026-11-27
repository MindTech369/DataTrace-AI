import {loadCases, mockInvestigation} from './mockApi.js';

export const USE_MOCK = true;
export const getTestCases = loadCases;

export async function runInvestigation(input, options = {}) {
  if (USE_MOCK) return mockInvestigation(input, options);
  const response = await fetch('/api/investigate', {
    method: 'POST',
    headers: {'Content-Type': 'application/json', Accept: 'application/json'},
    body: JSON.stringify(input)
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const result = await response.json();
  if (!result || typeof result !== 'object' || Array.isArray(result)) throw new Error('Invalid investigation response');
  return result;
}

export async function runAllTests({onProgress} = {}) {
  const cases = await getTestCases();
  const runs = [];
  for (const test of cases) {
    try {
      const result = await runInvestigation(test.input, {simulate: false});
      runs.push({test, result});
    } catch (error) {
      runs.push({test, error: error.message});
    }
    onProgress?.(runs.length, cases.length);
    if (USE_MOCK && onProgress) await new Promise((resolve) => setTimeout(resolve, 90));
  }
  return runs;
}

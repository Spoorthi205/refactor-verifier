import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { mockClient } from '../src/api/mockClient.js';
import { extractFunctions, MOCK_SAMPLES, SCENARIO_ORDER } from '../src/api/mockData.js';

// Run mockClient through every scenario in milliseconds by advancing Date.now.
async function runMockToCompletion(sample, code, tests, mode = 'full') {
  const realNow = Date.now;
  let fakeNow = realNow();
  Date.now = () => fakeNow;
  try {
    const { run_id: runId } = await mockClient.startRun({ sample, code, tests, mode, max_attempts: 3 });
    fakeNow += 20_000; // jump past all mock stages so the run is finished
    return await mockClient.getRun(runId);
  } finally {
    Date.now = realNow;
  }
}

test('every mock run preserves original function names and parameters across all scenarios', async () => {
  const cases = [
    ...Object.entries(MOCK_SAMPLES).map(([name, sample]) => ({
      label: name,
      sample: name,
      code: sample.code,
      tests: sample.tests,
    })),
    {
      label: 'custom_pasted',
      sample: null,
      code: 'def custom_calc(alpha, beta=2):\n    return alpha + beta\n',
      tests: 'from solution import custom_calc\n\ndef test_calc():\n    assert custom_calc(1) == 3\n',
    },
  ];

  const seenVerdicts = [];
  for (const item of cases) {
    const expectedFns = extractFunctions(item.code);
    assert.ok(expectedFns.length > 0, `${item.label} should define at least one function`);

    // Each call to startRun advances through SCENARIO_ORDER (accepted, retry, rejected).
    for (let i = 0; i < SCENARIO_ORDER.length; i += 1) {
      const scenario = SCENARIO_ORDER[i];
      const run = await runMockToCompletion(item.sample, item.code, item.tests);
      seenVerdicts.push(`${item.label}:${scenario}=${run.verdict}`);

      assert.equal(run.status, 'finished');
      assert.deepEqual(
        extractFunctions(run.final_code),
        expectedFns,
        `${item.label} (${scenario}) final_code changed function signatures`,
      );

      for (const attempt of run.attempts) {
        assert.deepEqual(
          extractFunctions(attempt.candidate_code),
          expectedFns,
          `${item.label} (${scenario}) attempt ${attempt.attempt_no} changed function signatures`,
        );
      }

      if (run.verdict === 'rejected') {
        assert.equal(run.final_code, item.code, `${item.label} rejected run must keep original_code`);
      } else {
        assert.notEqual(run.final_code, item.code, `${item.label} ${scenario} run should produce refactored code`);
      }
    }
  }
  assert.equal(seenVerdicts.length, cases.length * SCENARIO_ORDER.length);
});

test('seeded history runs also match their original function signatures', async () => {
  for (const id of [101, 102, 103]) {
    const run = await mockClient.getRun(id);
    const expectedFns = extractFunctions(run.original_code);
    assert.deepEqual(extractFunctions(run.final_code), expectedFns);
    for (const attempt of run.attempts) {
      assert.deepEqual(extractFunctions(attempt.candidate_code), expectedFns);
    }
  }
});

test('pricing config calculates 612 input + 288 output tokens as about $0.00021', () => {
  const pricing = JSON.parse(readFileSync(new URL('../src/config/pricing.json', import.meta.url), 'utf8'));
  assert.equal(pricing.default.input_per_million, 0.1);
  assert.equal(pricing.default.output_per_million, 0.5);
  const dollars = (612 * pricing.default.input_per_million + 288 * pricing.default.output_per_million) / 1_000_000;
  assert.equal(dollars.toFixed(5), '0.00021');
});

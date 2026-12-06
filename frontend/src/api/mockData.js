// Fake but realistic data shaped exactly like the API contract (docs/api-contract.md).

export const MOCK_SAMPLES = {
  s02_dedupe: {
    code: `def dedupe(items):
    out = []
    for i in range(len(items)):
        found = False
        for j in range(len(out)):
            if out[j] == items[i]:
                found = True
        if found == False:
            out.append(items[i])
    return out
`,
    tests: `from solution import dedupe

def test_order_kept():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]
`,
  },
  s05_discount: {
    code: `def final_price(price, is_member, quantity):
    total = price * quantity
    if is_member:
        total = total * 0.9
    return round(total, 2)
`,
    tests: `from solution import final_price

def test_member():
    assert final_price(10, True, 1) == 9.0
`,
  },
  s08_sort_scores: {
    code: `def top_scores(scores, n):
    copy = []
    for s in scores:
        copy.append(s)
    copy.sort(reverse=True)
    return copy[:n]
`,
    tests: `from solution import top_scores

def test_top_two():
    assert top_scores([5, 9, 1, 7], 2) == [9, 7]
`,
  },
};

// Plausible refactors and failing retry attempts matched to each mock sample.
const SAMPLE_CANDIDATES = {
  s02_dedupe: {
    clean: `def dedupe(items):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
    return out
`,
    broken1: `def dedupe(items):
    return sorted(set(items))
`,
    broken2: `def dedupe(items):
    return list(dict.fromkeys(items))
`,
    timeout: `def dedupe(items):
    while True:
        pass
`,
  },
  s05_discount: {
    clean: `def final_price(price, is_member, quantity):
    rate = 0.9 if is_member else 1
    return round(price * quantity * rate, 2)
`,
    broken1: `def final_price(price, is_member, quantity):
    rate = 0.9 if is_member else 1.0
    return round(price * quantity * rate, 2)
`,
    broken2: `def final_price(price, is_member, quantity):
    return round(price * quantity * 0.9, 2)
`,
    timeout: `def final_price(price, is_member, quantity):
    while True:
        pass
`,
  },
  s08_sort_scores: {
    clean: `def top_scores(scores, n):
    return sorted(scores, reverse=True)[:n]
`,
    broken1: `def top_scores(scores, n):
    scores.sort(reverse=True)
    return scores[:n]
`,
    broken2: `def top_scores(scores, n):
    return sorted(scores)[:n]
`,
    timeout: `def top_scores(scores, n):
    while True:
        pass
`,
  },
};

// Extract function names and parameter lists so custom code keeps its exact signatures.
export function extractFunctions(code) {
  const found = [];
  const regex = /^[ \t]*(async\s+def|def)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)/gm;
  let match;
  while ((match = regex.exec(code)) !== null) {
    found.push({ keyword: match[1], name: match[2], params: match[3].trim() });
  }
  return found;
}

function sameSignatures(a, b) {
  const left = extractFunctions(a);
  const right = extractFunctions(b);
  return (
    left.length === right.length &&
    left.every((fn, i) => fn.name === right[i].name && fn.params === right[i].params)
  );
}

// Fallback generator for pasted/edited code so candidate_code always defines the same functions.
function buildFromSignatures(originalCode, kind) {
  const fns = extractFunctions(originalCode);
  if (fns.length === 0) return `# mock ${kind}\n${originalCode}`;
  if (kind === 'clean') {
    return `# Refactored (mock)\n${originalCode}`;
  }
  const body = kind === 'timeout' ? '    while True:\n        pass' : '    return None  # mock failing attempt';
  return fns.map((fn) => `${fn.keyword} ${fn.name}(${fn.params}):\n${body}\n`).join('\n');
}

// Resolve final_code and per-attempt candidate_code matching the run's original_code.
export function resolveMockCode(run, scenarioName) {
  const sample = run.sample && MOCK_SAMPLES[run.sample];
  const tailored = sample && sameSignatures(run.original_code, sample.code) ? SAMPLE_CANDIDATES[run.sample] : null;
  const pick = (key, fallbackKind) => (tailored ? tailored[key] : buildFromSignatures(run.original_code, fallbackKind));

  if (scenarioName === 'accepted') {
    const clean = pick('clean', 'clean');
    return { finalCode: clean, candidateFor: () => clean };
  }
  if (scenarioName === 'retry') {
    const clean = pick('clean', 'clean');
    const broken = pick('broken1', 'broken');
    return { finalCode: clean, candidateFor: (n) => (n === 1 ? broken : clean) };
  }
  // Rejected runs keep the original code unchanged.
  return {
    finalCode: run.original_code,
    candidateFor: (n) => (n === 2 ? pick('timeout', 'timeout') : pick(n === 1 ? 'broken1' : 'broken2', 'broken')),
  };
}

const layer = (name, status, summary) => ({ name, status, summary });
const metrics = (c, cMax, mi, lines) => ({
  complexity: { before: c[0], after: c[1] },
  complexity_max: { before: cMax[0], after: cMax[1] },
  maintainability: { before: mi[0], after: mi[1] },
  lines: { before: lines[0], after: lines[1] },
});

// The three situations the UI must handle: accepted first try, fixed by a retry, and rejected.
export const SCENARIOS = {
  accepted: {
    sample: 's02_dedupe',
    verdict: 'accepted',
    metrics: metrics([5, 3], [5, 3], [71.2, 84.5], [8, 5]),
    oracle: { behavior_preserved: true, summary: 'differential: passed' },
    input_tokens: 175,
    output_tokens: 43,
    duration_seconds: 9.4,
    attempts: [
      {
        attempt_no: 1,
        status: 'passed',
        feedback: '',
        test_seconds: 3.1,
        layers: [
          layer('provided_tests', 'passed', '4 tests passed'),
          layer('supplementary_tests', 'passed', '6 tests passed'),
          layer('differential', 'passed', '1 tests passed'),
          layer('change_check', 'passed', 'complexity 5 -> 3'),
        ],
      },
    ],
  },
  retry: {
    sample: 's05_discount',
    verdict: 'accepted',
    metrics: metrics([2, 2], [2, 2], [78.0, 82.3], [6, 5]),
    oracle: { behavior_preserved: true, summary: 'differential: passed' },
    input_tokens: 612,
    output_tokens: 288,
    duration_seconds: 21.7,
    attempts: [
      {
        attempt_no: 1,
        status: 'failed',
        feedback:
          '[differential] 1 of 1 tests failed (failed):\nFAILED test_differential.py::test_same_behaviour - output differed from original on edge-case input',
        test_seconds: 5.2,
        layers: [
          layer('provided_tests', 'passed', '4 tests passed'),
          layer('differential', 'failed', '1 of 1 failed'),
          layer('change_check', 'passed', 'complexity 2 -> 2'),
        ],
      },
      {
        attempt_no: 2,
        status: 'passed',
        feedback: '',
        test_seconds: 5.0,
        layers: [
          layer('provided_tests', 'passed', '4 tests passed'),
          layer('differential', 'passed', '1 tests passed'),
          layer('change_check', 'passed', 'complexity 2 -> 2'),
        ],
      },
    ],
  },
  rejected: {
    sample: 's08_sort_scores',
    verdict: 'rejected',
    metrics: metrics([4, 4], [4, 4], [80.1, 80.1], [7, 7]),
    oracle: { behavior_preserved: true, summary: 'differential: passed' },
    input_tokens: 840,
    output_tokens: 410,
    duration_seconds: 33.8,
    attempts: [1, 2, 3].map((n) => ({
      attempt_no: n,
      status: n === 2 ? 'timeout' : 'failed',
      feedback:
        n === 2
          ? 'Tests did not finish within 30 seconds (infinite loop?).'
          : '[differential] 1 of 1 tests failed (failed):\nFAILED test_differential.py::test_same_behaviour - behaviour differed from original',
      test_seconds: n === 2 ? 30 : 4.8,
      layers: [
        layer('provided_tests', n === 2 ? 'timeout' : 'passed', n === 2 ? 'timeout' : '4 tests passed'),
        layer('differential', n === 2 ? 'skipped' : 'failed', n === 2 ? 'not run' : '1 of 1 failed'),
        layer('change_check', 'passed', 'complexity 4 -> 3'),
      ],
    })),
  },
};

export const SCENARIO_ORDER = ['accepted', 'retry', 'rejected'];

export const MOCK_EVALUATION = {
  generated_at: '2026-12-07T12:00:00Z',
  dataset_size: 30,
  setups: [
    ['baseline', 'Baseline (no checks)', 90, 0.74, 0.64, 0.82, 2.6, 1.0, 0, 3.1, 310, 120],
    ['verify_only', 'Provided tests, one try', 90, 0.88, 0.8, 0.93, 2.4, 1.0, 0, 6.5, 320, 125],
    ['verify_retry', 'Provided tests + retries', 90, 0.91, 0.84, 0.95, 2.5, 1.3, 7, 11.2, 480, 190],
    ['full', 'Full verification', 90, 0.97, 0.91, 0.99, 2.1, 1.4, 9, 38.0, 1500, 800],
  ].map(([setup, label, runs, rate, low, high, drop, attempts, fixed, seconds, tin, tout]) => ({
    setup,
    label,
    runs,
    behavior_preserved_rate: rate,
    ci_low: low,
    ci_high: high,
    avg_complexity_drop: drop,
    avg_attempts: attempts,
    retry_fixed: fixed,
    avg_seconds: seconds,
    avg_input_tokens: tin,
    avg_output_tokens: tout,
  })),
};

import { ApiError } from './ApiError.js';
import {
  MOCK_EVALUATION,
  MOCK_SAMPLES,
  resolveMockCode,
  SCENARIO_ORDER,
  SCENARIOS,
} from './mockData.js';

const STEP_MS = 1200; // how long each fake stage lasts, so the progress UI is visible
const delay = (ms = 150) => new Promise((resolve) => setTimeout(resolve, ms));

// Runs live in memory. Their status is worked out from elapsed time, so no timers need cleaning up.
const runs = new Map();
let nextId = 200;

// Past runs so History is not empty on first open (they are already finished).
function seedRun(id, scenarioName, mode, minutesAgo) {
  const scenario = SCENARIOS[scenarioName];
  const original = MOCK_SAMPLES[scenario.sample];
  runs.set(id, {
    id,
    scenarioName,
    mode,
    sample: scenario.sample,
    original_code: original.code,
    max_attempts: 3,
    startedAt: Date.now() - minutesAgo * 60000 - 60000,
    createdAt: new Date(Date.now() - minutesAgo * 60000).toISOString(),
  });
}
seedRun(101, 'accepted', 'full', 5);
seedRun(102, 'retry', 'full', 12);
seedRun(103, 'rejected', 'verify_retry', 30);

// Build the Run object (see the contract) for a fake run at the current moment.
function buildRun(run) {
  const scenario = SCENARIOS[run.scenarioName];
  const total = scenario.attempts.length;
  // Steps: (generating, verifying) for each attempt, then analyzing, then done.
  const step = Math.floor((Date.now() - run.startedAt) / STEP_MS);
  const finished = step >= total * 2 + 1;
  const attemptNumber = Math.min(Math.floor(step / 2) + 1, total);
  const stage = finished ? 'done' : step === total * 2 ? 'analyzing' : step % 2 === 0 ? 'generating' : 'verifying';
  const doneCount = finished || stage === 'analyzing' ? total : Math.floor(step / 2);

  const { finalCode, candidateFor } = resolveMockCode(run, run.scenarioName);
  const attempts = scenario.attempts.slice(0, doneCount).map((a) => ({
    ...a,
    candidate_code: candidateFor(a.attempt_no),
  }));
  const tokenShare = finished ? 1 : (doneCount + 1) / (total + 1);
  return {
    id: run.id,
    sample: run.sample,
    mode: run.mode,
    model: 'mock-model',
    status: finished ? 'finished' : 'running',
    stage,
    verdict: finished ? scenario.verdict : null,
    created_at: run.createdAt,
    duration_seconds: finished ? scenario.duration_seconds : null,
    current_attempt: finished ? total : attemptNumber,
    max_attempts: run.max_attempts,
    input_tokens: Math.round(scenario.input_tokens * tokenShare),
    output_tokens: Math.round(scenario.output_tokens * tokenShare),
    original_code: run.original_code,
    // A rejected run keeps the original code, exactly like the real backend.
    final_code: finished ? finalCode : null,
    metrics: finished ? scenario.metrics : null,
    oracle: finished ? scenario.oracle : null,
    attempts,
    error: null,
  };
}

export const mockClient = {
  async health() {
    await delay(50);
    return { status: 'ok', model: 'mock-model' };
  },
  async listSamples() {
    await delay();
    return { items: Object.keys(MOCK_SAMPLES) };
  },
  async getSample(name) {
    await delay();
    const sample = MOCK_SAMPLES[name];
    if (!sample) throw new ApiError(`unknown sample: ${name}`, 404);
    return { name, ...sample };
  },
  async startRun(body) {
    await delay();
    // Cycle through the scenarios so every kind of result can be seen by pressing Run repeatedly.
    const scenarioName = SCENARIO_ORDER[(nextId - 200) % SCENARIO_ORDER.length];
    const id = nextId++;
    runs.set(id, {
      id,
      scenarioName,
      mode: body.mode,
      sample: body.sample ?? null,
      original_code: body.code,
      max_attempts: body.max_attempts,
      startedAt: Date.now(),
      createdAt: new Date().toISOString(),
    });
    return { run_id: id };
  },
  async getRun(id) {
    await delay(80);
    const run = runs.get(Number(id));
    if (!run) throw new ApiError(`run ${id} not found`, 404);
    return buildRun(run);
  },
  async listRuns(limit, offset) {
    await delay();
    const all = [...runs.values()].sort((a, b) => b.id - a.id).map(buildRun);
    const items = all.slice(offset, offset + limit).map((r) => ({
      id: r.id,
      sample: r.sample,
      mode: r.mode,
      verdict: r.verdict,
      status: r.status,
      attempts: r.current_attempt,
      created_at: r.created_at,
      duration_seconds: r.duration_seconds,
      complexity_before: r.metrics ? r.metrics.complexity.before : null,
      complexity_after: r.metrics ? r.metrics.complexity.after : null,
    }));
    return { total: all.length, items };
  },
  async getEvaluation() {
    await delay();
    return MOCK_EVALUATION;
  },
};

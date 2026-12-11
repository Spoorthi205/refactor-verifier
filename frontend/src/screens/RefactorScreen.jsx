import { useState } from 'react';
import { api } from '../api/index.js';
import CodeEditor from '../components/CodeEditor.jsx';
import RunProgress from '../components/RunProgress.jsx';
import { ErrorBox, Loading } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { byteLength, MAX_BYTES } from '../format.js';

const MODES = [
  ['baseline', 'Baseline - no verification'],
  ['verify_only', 'Verify only - one try'],
  ['verify_retry', 'Verify + retry'],
  ['full', 'Full - all four layers + retry'],
];

export default function RefactorScreen() {
  const samples = useApi(() => api.listSamples(), 'samples');
  const [sampleName, setSampleName] = useState('');
  const [loadedSample, setLoadedSample] = useState(null);
  const [code, setCode] = useState('');
  const [tests, setTests] = useState('');
  const [mode, setMode] = useState('full');
  const [maxAttempts, setMaxAttempts] = useState(3);
  const [runId, setRunId] = useState(null);
  const [formError, setFormError] = useState(null);
  const [busy, setBusy] = useState(false);

  const norm = (text) => text.replaceAll('\r\n', '\n');

  async function chooseSample(name) {
    setSampleName(name);
    setFormError(null);
    if (!name) {
      setLoadedSample(null);
      return;
    }
    try {
      const sample = await api.getSample(name);
      setLoadedSample({ name, code: norm(sample.code), tests: norm(sample.tests) });
      setCode(sample.code);
      setTests(sample.tests);
    } catch (error) {
      setFormError(error);
    }
  }

  function handleCodeChange(nextCode) {
    setCode(nextCode);
    // Editing away from a loaded sample turns it into custom code so the old sample's oracle/spec aren't misused.
    if (sampleName && loadedSample && norm(nextCode) !== loadedSample.code) {
      setSampleName('');
    }
  }

  function handleTestsChange(nextTests) {
    setTests(nextTests);
    if (sampleName && loadedSample && norm(nextTests) !== loadedSample.tests) {
      setSampleName('');
    }
  }

  async function run() {
    // Check the same rules as the server so the user gets an instant, clear message.
    if (!code.trim() || !tests.trim()) return setFormError(new Error('Both the code and the tests are required.'));
    if (byteLength(code) > MAX_BYTES || byteLength(tests) > MAX_BYTES) {
      return setFormError(new Error('Code and tests must each be under 20 KB.'));
    }
    setFormError(null);
    setBusy(true);
    try {
      const body = { code, tests, mode, max_attempts: maxAttempts };
      if (sampleName) body.sample = sampleName; // enables the sample's differential spec and oracle
      const { run_id: id } = await api.startRun(body);
      setRunId(id);
    } catch (error) {
      setFormError(error);
    } finally {
      setBusy(false);
    }
  }

  const singleAttempt = mode === 'baseline' || mode === 'verify_only';

  return (
    <div>
      <div className="controls">
        <label>
          Sample
          <select value={sampleName} onChange={(e) => chooseSample(e.target.value)} disabled={!samples.data}>
            <option value="">(paste your own code)</option>
            {samples.data?.items.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        </label>
        <label>
          Mode
          <select value={mode} onChange={(e) => setMode(e.target.value)}>
            {MODES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label>
          Max attempts
          <select
            value={maxAttempts}
            onChange={(e) => setMaxAttempts(Number(e.target.value))}
            disabled={singleAttempt}
            title={singleAttempt ? 'This mode always makes one attempt' : ''}
          >
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
        <button className="primary" onClick={run} disabled={busy}>{busy ? 'Starting...' : 'Run'}</button>
      </div>

      {samples.loading && <Loading text="Loading samples..." />}
      {samples.error && <ErrorBox error={samples.error} onRetry={samples.reload} />}
      {formError && <ErrorBox error={formError} />}

      <div className="editors">
        <div>
          <h3>Code to refactor (solution.py)</h3>
          <CodeEditor value={code} onChange={handleCodeChange} />
        </div>
        <div>
          <h3>Tests (test_solution.py)</h3>
          <CodeEditor value={tests} onChange={handleTestsChange} />
        </div>
      </div>

      {runId != null && <RunProgress key={runId} runId={runId} />}
    </div>
  );
}

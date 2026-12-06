import { DiffEditor } from '@monaco-editor/react';
import { estimateCost, formatCost, formatDate, formatSeconds } from '../format.js';
import { VerdictBadge } from './States.jsx';

const METRIC_ROWS = [
  ['complexity', 'Total complexity', 'lower is better'],
  ['complexity_max', 'Worst function complexity', 'lower is better'],
  ['maintainability', 'Maintainability index', 'higher is better'],
  ['lines', 'Lines of code', 'lower is better'],
];

function MetricsTable({ metrics }) {
  if (!metrics) return <p className="muted">Metrics are not available (the final code could not be analysed).</p>;
  return (
    <table>
      <thead>
        <tr><th>Metric</th><th>Before</th><th>After</th><th>Change</th></tr>
      </thead>
      <tbody>
        {METRIC_ROWS.map(([key, label, hint]) => {
          const { before, after } = metrics[key];
          const change = Math.round((after - before) * 100) / 100;
          return (
            <tr key={key}>
              <td>{label} <span className="muted">({hint})</span></td>
              <td>{before}</td>
              <td>{after}</td>
              <td>{change > 0 ? `+${change}` : change}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function OracleLine({ oracle }) {
  if (!oracle) return null;
  const { behavior_preserved: ok, summary } = oracle;
  const text = ok === true ? 'Behaviour preserved' : ok === false ? 'Behaviour CHANGED' : 'Not checked';
  return (
    <p>
      <strong>Independent check: </strong>
      <span className={`badge badge-${ok === true ? 'accepted' : ok === false ? 'rejected' : 'unverified'}`}>{text}</span>{' '}
      <span className="muted">{summary}</span>
    </p>
  );
}

export function AttemptTimeline({ attempts }) {
  if (attempts.length === 0) return <p className="muted">No attempts finished yet.</p>;
  return (
    <ol className="timeline">
      {attempts.map((attempt) => (
        <li key={attempt.attempt_no}>
          <div className="timeline-head">
            <strong>Attempt {attempt.attempt_no}</strong>
            <span className={`badge badge-${attempt.status}`}>{attempt.status}</span>
            <span className="muted">{formatSeconds(attempt.test_seconds)}</span>
          </div>
          <ul className="layers">
            {attempt.layers.map((layer) => (
              <li key={layer.name} className={`layer layer-${layer.status}`}>
                {layer.name}: {layer.status} <span className="muted">({layer.summary})</span>
              </li>
            ))}
          </ul>
          {attempt.feedback && (
            <>
              <p className="muted">Feedback sent back to the model:</p>
              <pre>{attempt.feedback}</pre>
            </>
          )}
          <details>
            <summary>Show this attempt&apos;s code</summary>
            <pre>{attempt.candidate_code}</pre>
          </details>
        </li>
      ))}
    </ol>
  );
}

// The full result of a finished run.
export default function RunView({ run }) {
  return (
    <section className="run-view">
      <h2>
        Run #{run.id} <VerdictBadge verdict={run.verdict} status={run.status} />
      </h2>
      <p className="muted">
        {run.sample ?? 'pasted code'} - mode <strong>{run.mode}</strong> - model {run.model} - {formatDate(run.created_at)}
      </p>

      {run.error && (
        <div className="state state-error" role="alert">
          <strong>The run failed:</strong> {run.error}
        </div>
      )}
      {run.verdict === 'rejected' && (
        <p className="note">Every attempt failed verification, so your original code was kept unchanged.</p>
      )}
      {run.verdict === 'unverified' && (
        <p className="note">Baseline mode does not verify anything: this code is the model&apos;s raw output.</p>
      )}

      <div className="stats">
        <div><span className="muted">Duration</span><strong>{formatSeconds(run.duration_seconds)}</strong></div>
        <div><span className="muted">Attempts</span><strong>{run.current_attempt} / {run.max_attempts}</strong></div>
        <div><span className="muted">Tokens in / out</span><strong>{run.input_tokens} / {run.output_tokens}</strong></div>
        <div><span className="muted">Estimated cost</span><strong>{formatCost(estimateCost(run))}</strong></div>
      </div>

      <OracleLine oracle={run.oracle} />

      {run.final_code != null && (
        <>
          <h3>Original (left) vs final (right)</h3>
          <div className="editor-box">
            <DiffEditor
              height={340}
              language="python"
              theme="vs-dark"
              original={run.original_code}
              modified={run.final_code}
              loading={<p className="state">Loading diff...</p>}
              options={{ readOnly: true, renderSideBySide: true, useInlineViewWhenSpaceIsLimited: false, minimap: { enabled: false }, fontSize: 13 }}
            />
          </div>
        </>
      )}

      <h3>Code quality</h3>
      <MetricsTable metrics={run.metrics} />

      <h3>Attempts</h3>
      <AttemptTimeline attempts={run.attempts} />
    </section>
  );
}

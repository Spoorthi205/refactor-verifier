import { useRunPolling } from '../hooks/useRunPolling.js';
import { ErrorBox, Loading } from './States.jsx';
import RunView, { AttemptTimeline } from './RunView.jsx';

const STAGES = ['generating', 'verifying', 'analyzing', 'done'];

// Shows a run while it is in progress (polling) and the full result once it is finished.
// Render it with key={runId} so a new run starts with a clean state.
export default function RunProgress({ runId }) {
  const { run, error } = useRunPolling(runId);

  if (!run && !error) return <Loading text={`Starting run #${runId}...`} />;
  if (!run) return <ErrorBox error={error} />;

  const finished = run.status === 'finished' || run.status === 'error';
  return (
    <>
      {error && <p className="state state-error">Connection problem, retrying: {error.message}</p>}
      {finished ? (
        <RunView run={run} />
      ) : (
        <section>
          <h2>Run #{run.id} is {run.status}</h2>
          <ol className="stages">
            {STAGES.map((stage) => (
              <li key={stage} className={stage === run.stage ? 'stage-current' : ''}>{stage}</li>
            ))}
          </ol>
          <p>
            Attempt {run.current_attempt} of {run.max_attempts} - {run.input_tokens} tokens in, {run.output_tokens} out
          </p>
          <AttemptTimeline attempts={run.attempts} />
        </section>
      )}
    </>
  );
}

import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/index.js';
import { Empty, ErrorBox, Loading } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { downloadText, toCsv } from '../format.js';

const CSV_COLUMNS = [
  'setup', 'label', 'runs', 'behavior_preserved_rate', 'ci_low', 'ci_high', 'avg_complexity_drop',
  'avg_attempts', 'retry_fixed', 'avg_seconds', 'avg_input_tokens', 'avg_output_tokens',
];
const percent = (value) => `${(value * 100).toFixed(0)}%`;

export default function DashboardScreen() {
  const evaluation = useApi(() => api.getEvaluation(), 'evaluation');

  if (evaluation.loading) return <Loading text="Loading evaluation results..." />;
  if (evaluation.error) {
    // 404 just means the evaluation has not been run yet, which is not a failure.
    if (evaluation.error.status === 404) {
      return <Empty>No evaluation results yet. Run <code>python evaluation/run_evaluation.py</code> and refresh.</Empty>;
    }
    return <ErrorBox error={evaluation.error} onRetry={evaluation.reload} />;
  }

  const { setups, generated_at: generatedAt, dataset_size: datasetSize } = evaluation.data;
  if (setups.length === 0) return <Empty>The evaluation file contains no setups.</Empty>;

  return (
    <div>
      <p className="muted">{datasetSize} samples - generated {generatedAt}</p>
      <div className="controls">
        <button onClick={() => downloadText('evaluation.csv', toCsv(setups, CSV_COLUMNS))}>Export CSV</button>
      </div>

      <div className="charts">
        <div>
          <h3>Behaviour preserved rate (independent oracle)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={setups}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="setup" />
              <YAxis domain={[0, 1]} tickFormatter={percent} />
              <Tooltip formatter={percent} />
              <Bar dataKey="behavior_preserved_rate" name="Preserved" fill="#3b82f6" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div>
          <h3>Average complexity drop</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={setups}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="setup" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="avg_complexity_drop" name="Complexity points removed" fill="#10b981" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <table>
        <thead>
          <tr>
            <th>Setup</th><th>Runs</th><th>Preserved</th><th>95% interval</th><th>Complexity drop</th>
            <th>Attempts</th><th>Fixed by retry</th><th>Seconds</th><th>Tokens in / out</th>
          </tr>
        </thead>
        <tbody>
          {setups.map((s) => (
            <tr key={s.setup}>
              <td>{s.label}</td>
              <td>{s.runs}</td>
              <td>{percent(s.behavior_preserved_rate)}</td>
              <td>{percent(s.ci_low)} to {percent(s.ci_high)}</td>
              <td>{s.avg_complexity_drop.toFixed(1)}</td>
              <td>{s.avg_attempts.toFixed(1)}</td>
              <td>{s.retry_fixed}</td>
              <td>{s.avg_seconds.toFixed(1)}</td>
              <td>{Math.round(s.avg_input_tokens)} / {Math.round(s.avg_output_tokens)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

import { useState } from 'react';
import { api } from '../api/index.js';
import RunProgress from '../components/RunProgress.jsx';
import { Empty, ErrorBox, Loading, VerdictBadge } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { formatDate, formatSeconds } from '../format.js';

const PAGE_SIZE = 10; // rows shown per page
const FETCH_LIMIT = 200; // the API maximum; filtering happens here, so we need all runs, not one page
const FILTERS = ['all', 'accepted', 'rejected', 'unverified', 'in progress'];

function matchesFilter(run, filter) {
  if (filter === 'all') return true;
  if (filter === 'in progress') return run.verdict == null && run.status !== 'error';
  return run.verdict === filter;
}

export default function HistoryScreen() {
  const [page, setPage] = useState(0);
  const [filter, setFilter] = useState('all');
  const [selectedId, setSelectedId] = useState(null);
  const runs = useApi(() => api.listRuns(FETCH_LIMIT, 0), 'all-runs');

  if (selectedId != null) {
    return (
      <div>
        <button onClick={() => setSelectedId(null)}>&larr; Back to history</button>
        <RunProgress key={selectedId} runId={selectedId} />
      </div>
    );
  }

  const total = runs.data?.total ?? 0;
  // Filter first, then split into pages, so a filter finds matches on every page.
  const matching = runs.data?.items.filter((run) => matchesFilter(run, filter)) ?? [];
  const visible = matching.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  return (
    <div>
      <div className="controls">
        <label>
          Verdict
          <select value={filter} onChange={(e) => { setFilter(e.target.value); setPage(0); }}>
            {FILTERS.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        </label>
        <button onClick={runs.reload}>Refresh</button>
      </div>

      {runs.loading && <Loading text="Loading runs..." />}
      {runs.error && <ErrorBox error={runs.error} onRetry={runs.reload} />}
      {runs.data && total === 0 && <Empty>No runs yet. Start one on the Refactor tab.</Empty>}
      {runs.data && total > 0 && matching.length === 0 && <Empty>No runs match the filter.</Empty>}

      {visible.length > 0 && (
        <table className="clickable">
          <thead>
            <tr><th>#</th><th>Sample</th><th>Mode</th><th>Verdict</th><th>Attempts</th><th>Complexity</th><th>Time</th><th>Created</th></tr>
          </thead>
          <tbody>
            {visible.map((run) => (
              <tr key={run.id} onClick={() => setSelectedId(run.id)}>
                <td>{run.id}</td>
                <td>{run.sample ?? 'pasted code'}</td>
                <td>{run.mode ?? '-'}</td>
                <td><VerdictBadge verdict={run.verdict} status={run.status} /></td>
                <td>{run.attempts}</td>
                <td>{run.complexity_before == null ? '-' : `${run.complexity_before} -> ${run.complexity_after}`}</td>
                <td>{formatSeconds(run.duration_seconds)}</td>
                <td>{formatDate(run.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {matching.length > PAGE_SIZE && (
        <div className="controls">
          <button onClick={() => setPage(page - 1)} disabled={page === 0}>Previous</button>
          <span>Page {page + 1} of {Math.ceil(matching.length / PAGE_SIZE)}</span>
          <button onClick={() => setPage(page + 1)} disabled={(page + 1) * PAGE_SIZE >= matching.length}>Next</button>
        </div>
      )}
    </div>
  );
}

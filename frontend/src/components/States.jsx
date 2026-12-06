// Small shared pieces for the three states every data screen needs.
export function Loading({ text = 'Loading...' }) {
  return <p className="state">{text}</p>;
}

export function ErrorBox({ error, onRetry }) {
  return (
    <div className="state state-error" role="alert">
      <p>{error.message}</p>
      {onRetry && <button onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function Empty({ children }) {
  return <p className="state">{children}</p>;
}

export function OfflineBanner() {
  return (
    <div className="banner" role="alert">
      The backend is not reachable. Start it with <code>python -m uvicorn app.main:create_app --factory --port 8000</code>{' '}
      (or set <code>VITE_USE_MOCK=true</code> to use fake data). This page retries automatically.
    </div>
  );
}

export function VerdictBadge({ verdict, status }) {
  // While a run is not finished it has no verdict, so show its status instead.
  const key = status === 'error' ? 'error' : (verdict ?? status ?? 'unknown');
  return <span className={`badge badge-${key}`}>{key}</span>;
}

import { useEffect, useState } from 'react';
import { api } from '../api/index.js';

const DONE_STATUSES = ['finished', 'error'];

// Polls one run every second until it finishes. The cleanup function stops the timer on unmount,
// so a closed tab or a new run never leaves a timer running in the background.
export function useRunPolling(runId) {
  const [run, setRun] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    let busy = false; // skip a tick if the previous request is still in flight

    async function tick() {
      if (busy) return;
      busy = true;
      try {
        const data = await api.getRun(runId);
        if (cancelled) return;
        setRun(data);
        setError(null);
        if (DONE_STATUSES.includes(data.status)) clearInterval(timer);
      } catch (caught) {
        if (!cancelled) setError(caught); // keep polling: the backend may come back
      } finally {
        busy = false;
      }
    }

    const timer = setInterval(tick, 1000);
    tick(); // do not wait a full second for the first answer
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [runId]);

  return { run, error };
}

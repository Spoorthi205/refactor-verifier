import { useEffect, useRef, useState } from 'react';

// Loads data once per `key` (and again when reload() is called). Returns loading/error/data for the three UI states.
export function useApi(fetcher, key) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [reloadCount, setReloadCount] = useState(0);
  // Keep the latest fetcher in a ref so callers can pass an inline arrow function without re-triggering the effect.
  const fetcherRef = useRef(fetcher);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });

  useEffect(() => {
    let cancelled = false; // ignore a slow answer that arrives after we moved on or unmounted
    setState((previous) => ({ ...previous, loading: true, error: null }));
    fetcherRef
      .current()
      .then((data) => !cancelled && setState({ data, error: null, loading: false }))
      .catch((error) => !cancelled && setState({ data: null, error, loading: false }));
    return () => {
      cancelled = true;
    };
  }, [key, reloadCount]);

  return { ...state, reload: () => setReloadCount((count) => count + 1) };
}

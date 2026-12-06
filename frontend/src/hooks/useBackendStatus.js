import { useEffect, useState } from 'react';
import { api } from '../api/index.js';

// Checks the backend every 5 seconds so the app can show a banner when it is unreachable.
export function useBackendStatus() {
  const [online, setOnline] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function check() {
      try {
        await api.health();
        if (!cancelled) setOnline(true);
      } catch {
        if (!cancelled) setOnline(false);
      }
    }
    check();
    const timer = setInterval(check, 5000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, []);

  return online;
}

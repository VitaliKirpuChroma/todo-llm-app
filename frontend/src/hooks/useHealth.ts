import { useEffect, useState } from 'react';
import { tasksApi } from '../api/client';
import type { Health } from '../api/types';

/**
 * Reads `GET /api/health` once so the header can say whether the LLM is
 * configured. Failures are deliberately silent: this is an optional hint, and
 * the real errors the user needs to see come from the task requests.
 */
export function useHealth(): Health | null {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    let cancelled = false;
    tasksApi
      .health()
      .then((result) => {
        if (!cancelled) setHealth(result);
      })
      .catch(() => {
        // Ignored on purpose — see the note above.
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return health;
}

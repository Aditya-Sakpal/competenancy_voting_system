import { useEffect, useRef, useState } from "react";

/**
 * Track elapsed milliseconds since the last time ``resetKey`` changed.
 *
 * Returns a live ``elapsedMs`` (updated ~4x/second for a smooth clock) and a
 * ``read()`` function that returns the exact elapsed time at call time — used
 * to record how long a question took.
 */
export function useElapsed(resetKey: string | number) {
  const startRef = useRef<number>(Date.now());
  const [elapsedMs, setElapsedMs] = useState(0);

  useEffect(() => {
    startRef.current = Date.now();
    setElapsedMs(0);
    const interval = window.setInterval(() => {
      setElapsedMs(Date.now() - startRef.current);
    }, 250);
    return () => window.clearInterval(interval);
  }, [resetKey]);

  const read = () => Date.now() - startRef.current;
  return { elapsedMs, read };
}

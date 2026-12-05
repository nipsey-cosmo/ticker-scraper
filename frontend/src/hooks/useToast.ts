import { useCallback, useEffect, useRef, useState } from 'react';

const DISMISS_AFTER = 3200;

export const useToast = () => {
  const [message, setMessage] = useState<string | null>(null);
  const timer = useRef<number>();

  const show = useCallback((next: string) => {
    window.clearTimeout(timer.current);
    setMessage(next);
    timer.current = window.setTimeout(() => setMessage(null), DISMISS_AFTER);
  }, []);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  return { message, show, dismiss: useCallback(() => setMessage(null), []) };
};

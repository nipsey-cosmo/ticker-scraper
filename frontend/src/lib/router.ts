import { useEffect, useState } from 'react';

// WORKAROUND: see ADR-0023
const CHANGED = 'stocky:navigated';

export const navigate = (path: string) => {
  if (path === window.location.pathname) return;
  window.history.pushState(null, '', path);
  window.dispatchEvent(new Event(CHANGED));
  window.scrollTo({ top: 0 });
};

export const usePath = (): string => {
  const [path, setPath] = useState(() => window.location.pathname);

  useEffect(() => {
    const sync = () => setPath(window.location.pathname);
    window.addEventListener('popstate', sync);
    window.addEventListener(CHANGED, sync);
    return () => {
      window.removeEventListener('popstate', sync);
      window.removeEventListener(CHANGED, sync);
    };
  }, []);

  return path;
};

export const linkProps = (path: string) => ({
  href: path,
  onClick: (event: React.MouseEvent) => {
    if (event.defaultPrevented || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey || event.button !== 0) {
      return;
    }
    event.preventDefault();
    navigate(path);
  },
});

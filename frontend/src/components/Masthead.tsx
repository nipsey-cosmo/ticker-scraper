import { useMemo } from 'react';

const TITLE = 'Stock Pulse';

interface MastheadProps {
  flicker: boolean;
}

const Masthead = ({ flicker }: MastheadProps) => {
  // WORKAROUND: see ADR-0025
  const timings = useMemo(
    () =>
      Array.from(TITLE, () => ({
        // WORKAROUND: see ADR-0025
        delay: `-${(Math.random() * 2).toFixed(2)}s`,
        duration: `${(0.6 + Math.random() * 0.9).toFixed(2)}s`,
      })),
    [],
  );

  return (
    <span className="shrink-0 border-l border-rule pl-3 font-serif text-base font-bold tracking-tight md:pl-4 md:text-lg">
      {/* WORKAROUND: see ADR-0026 */}
      <span className="sr-only">{TITLE}</span>

      {Array.from(TITLE, (letter, index) => (
        <span
          key={index}
          aria-hidden="true"
          // WORKAROUND: see ADR-0025
          style={{
            color: '#000000',
            ...(flicker && {
              ['--flicker-delay' as string]: timings[index].delay,
              ['--flicker-duration' as string]: timings[index].duration,
            }),
          }}
          className={flicker ? 'animate-rgb-flicker' : undefined}
        >
          {/* WORKAROUND: see ADR-0025 */}
          {letter === ' ' ? ' ' : letter}
        </span>
      ))}
    </span>
  );
};

export default Masthead;

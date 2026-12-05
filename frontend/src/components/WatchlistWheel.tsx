import type { Stock } from '@/types/stock';

interface WatchlistWheelProps {
  stocks: Stock[];
  onClick: () => void;
}

const RADIUS = 15.5;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const GAP = 1.6;

const SEGMENT_COLORS = [
  '#0F5499', '#990F3D', '#0D7680', '#996A00',
  '#4B5C6B', '#7D3F8C', '#00875A', '#B34B00',
];

const WatchlistWheel = ({ stocks, onClick }: WatchlistWheelProps) => {
  const count = stocks.length;
  const segment = count > 0 ? CIRCUMFERENCE / count : CIRCUMFERENCE;

  return (
    <button
      type="button"
      onClick={onClick}
      // WORKAROUND: see ADR-0025
      className="group relative z-10 flex h-full shrink-0 items-center gap-2 border-r border-rule bg-paper pr-3 md:pr-4"
    >
      <span className="relative block h-9 w-9">
        <svg viewBox="0 0 40 40" className="h-9 w-9 -rotate-90" aria-hidden="true">
          <circle
            cx="20" cy="20" r={RADIUS}
            fill="none" stroke="#E6D9CE" strokeWidth="4"
          />
          {stocks.map((stock, index) => (
            <circle
              key={stock.symbol}
              cx="20" cy="20" r={RADIUS}
              fill="none"
              stroke={SEGMENT_COLORS[index % SEGMENT_COLORS.length]}
              strokeWidth="4"
              strokeDasharray={`${Math.max(segment - GAP, 0.5)} ${CIRCUMFERENCE}`}
              strokeDashoffset={-segment * index}
            />
          ))}
        </svg>
        <span className="absolute inset-0 flex items-center justify-center font-mono text-[11px] font-semibold text-ink-strong">
          {count}
        </span>
      </span>
      <span className="hidden text-xs font-semibold uppercase tracking-wide text-ink group-hover:text-ftblue sm:inline">
        Edit
      </span>
      {/* WORKAROUND: see ADR-0026 */}
      <span className="sr-only">
        {count === 1 ? 'stock followed' : 'stocks followed'} — open the watchlist editor
      </span>
    </button>
  );
};

export default WatchlistWheel;

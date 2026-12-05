import { Search, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

import ComboBox, { type ComboOption } from '@/components/ComboBox';
import FilterBar from '@/components/FilterBar';
import { useSectors } from '@/hooks/useSectors';
import { useWatchlist } from '@/hooks/useWatchlist';
import type { FeedFilter, SortKey } from '@/hooks/useStockNews';

interface SearchBarProps {
  filter: FeedFilter;
  onChange: (patch: Partial<FeedFilter>) => void;
  onClear: () => void;
}

const SORTS: { value: SortKey; label: string }[] = [
  { value: 'recent', label: 'Most recent' },
  { value: 'sentiment', label: 'Highest sentiment' },
  { value: 'coverage', label: 'Most news articles' },
  { value: 'symbol', label: 'By ticker (A–Z)' },
];

const controlClass =
  'border border-rule bg-paper py-1.5 pl-2 pr-6 text-xs text-ink focus:border-ftblue focus:outline-none';

const SearchBar = ({ filter, onChange, onClear }: SearchBarProps) => {
  const [text, setText] = useState(filter.query);
  const [tickerQuery, setTickerQuery] = useState('');
  const { data: sectors = [] } = useSectors();
  const { watchlist } = useWatchlist();

  useEffect(() => setText(filter.query), [filter.query]);

  // WORKAROUND: see ADR-0015
  const tickerOptions: ComboOption[] = useMemo(() => {
    const term = tickerQuery.trim().toLowerCase();
    return watchlist
      .filter(
        (stock) =>
          !term ||
          stock.symbol.toLowerCase().includes(term) ||
          (stock.name ?? '').toLowerCase().includes(term),
      )
      .map((stock) => ({ value: stock.symbol, label: stock.symbol, hint: stock.name }));
  }, [watchlist, tickerQuery]);

  const runSearch = () => onChange({ query: text.trim() });

  const activeFilters = [filter.symbol, filter.sector, filter.query.trim()].filter(Boolean);

  return (
    <FilterBar>
      <div className="relative w-full min-w-0 max-w-md flex-1">
          <Search
            className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            aria-label="Search news"
            autoComplete="off"
            value={text}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') {
                event.preventDefault();
                runSearch();
              }
            }}
            // WORKAROUND: see ADR-0026
            onInput={(event) => {
              if ((event.target as HTMLInputElement).value === '') onChange({ query: '' });
            }}
            placeholder="Search news"
            className="w-full border border-rule bg-paper py-1.5 pl-8 pr-3 text-sm text-ink placeholder:text-ink-muted focus:border-ftblue focus:outline-none"
          />
        </div>

        {/* WORKAROUND: see ADR-0026 */}
        <div className="flex shrink-0 items-center gap-1.5">
          <span className="text-[11px] uppercase tracking-wide text-ink-muted">Ticker</span>
          {filter.symbol ? (
            <button
              type="button"
              onClick={() => onChange({ symbol: null })}
              className="flex items-center gap-1.5 border border-ink-strong px-2 py-1 text-xs hover:bg-paper-tint"
            >
              <span className="font-mono font-semibold text-ftblue">{filter.symbol}</span>
              <X className="h-3 w-3" aria-hidden="true" />
              <span className="sr-only">— clear the ticker filter</span>
            </button>
          ) : (
            <ComboBox
              label="Filter news by stock ticker"
              placeholder="All tickers"
              query={tickerQuery}
              onQueryChange={setTickerQuery}
              options={tickerOptions}
              onSelect={(symbol) => onChange({ symbol })}
              emptyHint="No followed stock matches that."
              className="w-40"
            />
          )}
        </div>

        <label className="flex shrink-0 items-center gap-1.5">
          <span className="text-[11px] uppercase tracking-wide text-ink-muted">Sector</span>
          <select
            value={filter.sector ?? ''}
            onChange={(event) => onChange({ sector: event.target.value || null })}
            className={controlClass}
          >
            <option value="">All sectors</option>
            {sectors.map((sector) => (
              <option key={`${sector.level}:${sector.sector}`} value={sector.sector}>
                {/* WORKAROUND: see ADR-0015 */}
                {sector.level === 'industry' ? '  ' : ''}
                {sector.sector} ({sector.stockCount})
              </option>
            ))}
          </select>
        </label>

        <label className="flex shrink-0 items-center gap-1.5">
          <span className="text-[11px] uppercase tracking-wide text-ink-muted">Sort</span>
          <select
            value={filter.sort}
            onChange={(event) => onChange({ sort: event.target.value as SortKey })}
            className={controlClass}
          >
            {SORTS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>

        {activeFilters.length > 0 && (
          <button
            type="button"
            onClick={onClear}
            className="flex shrink-0 items-center gap-1.5 border border-ink-strong px-2 py-1 text-xs hover:bg-paper-tint"
          >
            <span className="font-mono font-semibold">{activeFilters.join(' · ')}</span>
            <span className="text-ink-muted">clear all</span>
            <X className="h-3 w-3" aria-hidden="true" />
          </button>
        )}
    </FilterBar>
  );
};

export default SearchBar;

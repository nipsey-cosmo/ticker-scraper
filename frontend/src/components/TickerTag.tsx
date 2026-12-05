import { useMoves } from '@/hooks/useMoves';
import { useSentiments } from '@/hooks/useSentiments';
import {
  changeClass,
  formatPercent,
  formatSentiment,
  sentimentDotClass,
} from '@/lib/format';

interface TickerTagProps {
  symbol: string;
  fallbackMove?: number | null;
  onSelect: (symbol: string) => void;
}

const TickerTag = ({ symbol, fallbackMove, onSelect }: TickerTagProps) => {
  const moves = useMoves();
  const sentiments = useSentiments();
  const move = moves.get(symbol) ?? fallbackMove ?? null;
  const sentiment = sentiments.get(symbol);

  return (
    <button
      type="button"
      onClick={() => onSelect(symbol)}
      className="ft-chip hover:bg-paper-tint transition-colors"
      title={`Filter the feed to ${symbol}`}
    >
      <span className="font-semibold text-ftblue">{symbol}</span>
      {move !== null && (
        <span className={changeClass(move)}>{formatPercent(move)}</span>
      )}
      {sentiment !== undefined && (
        <span className="inline-flex items-center gap-1 border-l border-rule-light pl-1.5">
          <span
            className={`inline-block h-1.5 w-1.5 rounded-full ${sentimentDotClass(sentiment)}`}
            aria-hidden="true"
          />
          <span className="text-ink-muted">{formatSentiment(sentiment)}</span>
        </span>
      )}
      {/* WORKAROUND: see ADR-0026 */}
      <span className="sr-only">
        {sentiment !== undefined ? ' sentiment — ' : ' — '}filter the feed to this ticker
      </span>
    </button>
  );
};

export default TickerTag;

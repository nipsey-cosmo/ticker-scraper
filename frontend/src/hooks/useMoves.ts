import { useMemo } from 'react';

import { useMovers } from './useInsights';
import { useWatchlist } from './useWatchlist';

export const useMoves = (): Map<string, number> => {
  const { watchlist } = useWatchlist();
  const { data: movers } = useMovers();

  return useMemo(() => {
    const moves = new Map<string, number>();
    for (const stock of watchlist) {
      if (stock.changePercent !== null && stock.changePercent !== undefined) {
        moves.set(stock.symbol, stock.changePercent);
      }
    }
    for (const mover of movers ?? []) {
      if (mover.changePercent !== null && mover.changePercent !== undefined) {
        moves.set(mover.symbol, mover.changePercent);
      }
    }
    return moves;
  }, [watchlist, movers]);
};

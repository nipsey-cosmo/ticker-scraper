import { useMemo } from 'react';

import { useMovers } from './useInsights';

export const useSentiments = (): Map<string, number> => {
  const { data: movers } = useMovers();

  return useMemo(() => {
    const scores = new Map<string, number>();
    for (const mover of movers ?? []) {
      if (mover.sentiment !== null && mover.sentiment !== undefined) {
        scores.set(mover.symbol, mover.sentiment);
      }
    }
    return scores;
  }, [movers]);
};

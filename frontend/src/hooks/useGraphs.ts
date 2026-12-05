import { useQuery } from '@tanstack/react-query';

import { getStockGraph, getUniverseGraph } from '@/services/graphsApi';

const STALE_TIME = 60_000;

export const useStockGraph = (symbol: string | null, days: number) =>
  useQuery({
    queryKey: ['graphs', 'stock', symbol, days],
    queryFn: () => getStockGraph(symbol as string, days),
    enabled: Boolean(symbol),
    staleTime: STALE_TIME,
  });

export const useUniverseGraph = (days: number) =>
  useQuery({
    queryKey: ['graphs', 'universe', days],
    queryFn: () => getUniverseGraph(days),
    staleTime: STALE_TIME,
  });
